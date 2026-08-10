import socket
import threading
import random

host = "127.0.0.1"
tcp_port = 7777
udp_port = 8888
buffer_size = 1024


doktorlar = {}
hastalar = {}
doktorlar_randevulu_hastalar = {}
doktorlar_randevusuz_hastalar = []
doktorlar_aktif_hasta = {}  # Hangi doktorun hangi hastayı gördüğünü takip etmek için

class Server:
    def __init__(self,server_tipi):

        if server_tipi == "TCP":
            self.server_socket = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
            self.port = tcp_port
            self.server_socket.bind(('',self.port))
            self.server_socket.listen(5) #5 Bağlantıya Kadar Kuyruğa Alabilir
            self.server_tipi = server_tipi
            threading.Thread(target=self.mesaj_dinle_tcp,daemon=True).start()
            print("TCP Server Aktif")

        elif server_tipi == "UDP":
            self.server_socket = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
            self.port = udp_port
            self.server_tipi = server_tipi
            self.server_socket.bind(('',self.port))
            threading.Thread(target=self.mesaj_dinle_udp,daemon=True).start()
            print("UDP Server Aktif")

    def siradaki_hasta(self,connect_socket, client_host_port):
        for key, value in doktorlar.items():
            if value['Socket Bilgileri'] == client_host_port:
                # Eğer doktorun aktif bir hastası varsa, muayene tamamlandı mesajı gönder
                if key in doktorlar_aktif_hasta and doktorlar_aktif_hasta[key] is not None:
                    hasta_id = doktorlar_aktif_hasta[key]
                    try:
                        connect_socket.send(f"{hasta_id} Hastasının Muayenesi Tamamlandı.".encode())
                    except:
                        print(f"Doktor {key} bağlantısında hata.")
                    
                    # Eğer randevulu hastalar listesinde ilk sıradaysa, listeden çıkar
                    if len(doktorlar_randevulu_hastalar[key]) > 0 and doktorlar_randevulu_hastalar[key][0] == hasta_id:
                        doktorlar_randevulu_hastalar[key].pop(0)
                    
                    # Hastaya "Geçmiş olsun" mesajı gönder ve bağlantısını kes
                    if hasta_id in hastalar:
                        try:
                            if hastalar[hasta_id]['Bağlantı Türü'] == "TCP":
                                hastalar[hasta_id]['Socket'].send("Geçmiş olsun. Bağlantınız sonlandırılıyor.".encode())
                                hastalar[hasta_id]['Socket'].close()
                            elif hastalar[hasta_id]['Bağlantı Türü'] == "UDP":
                                self.mesaj_gonder("Geçmiş olsun. Bağlantınız sonlandırılıyor.".encode(),
                                                hastalar[hasta_id]['Socket Bilgileri'], "UDP")
                            
                            print(f"{hasta_id} ayrıldı.")
                            # Hastayı sözlükten çıkar
                            del hastalar[hasta_id]
                        except Exception as e:
                            print(f"Hasta bağlantısını sonlandırırken hata oluştu: {e}")
                    
                    # Aktif hastayı temizle
                    doktorlar_aktif_hasta[key] = None
                
                # Sonraki hastayı çağır
                if len(doktorlar_randevulu_hastalar[key]) > 0:
                    print(f"{doktorlar_randevulu_hastalar[key][0]} --> {key}")
                    # Aktif hastayı güncelle
                    doktorlar_aktif_hasta[key] = doktorlar_randevulu_hastalar[key][0]
                    
                    if hastalar[doktorlar_randevulu_hastalar[key][0]]['Bağlantı Türü'] == "TCP":
                        self.mesaj_gonder(f"{doktorlar_randevulu_hastalar[key][0]} --> {key}".encode(),
                                        hastalar[doktorlar_randevulu_hastalar[key][0]]['Socket'], "TCP")
                        connect_socket.send(f"{doktorlar_randevulu_hastalar[key][0]} Adlı Hasta Çağırılmıştır".encode())
                    elif hastalar[doktorlar_randevulu_hastalar[key][0]]['Bağlantı Türü'] == "UDP":
                        self.mesaj_gonder(f"{doktorlar_randevulu_hastalar[key][0]} --> {key}".encode(),
                                        hastalar[doktorlar_randevulu_hastalar[key][0]]['Socket Bilgileri'], "UDP")
                        connect_socket.send(f"{doktorlar_randevulu_hastalar[key][0]} Adlı Hasta Çağırılmıştır".encode())
                    break
                elif len(doktorlar_randevusuz_hastalar) > 0:
                    connect_socket.send("Randevulu Hastalarınız Bitmiştir. Randevusuz Hastalara Geçiliyor".encode())                    
                    hasta_id = doktorlar_randevusuz_hastalar[0]
                    # Aktif hastayı güncelle
                    doktorlar_aktif_hasta[key] = hasta_id
                    
                    if hastalar[hasta_id]['Bağlantı Türü'] == "TCP":
                        self.mesaj_gonder(f"{hasta_id} --> {key}".encode(),
                                    hastalar[hasta_id]['Socket'], "TCP")
                        connect_socket.send(f"{hasta_id} Adlı Hasta Çağırılmıştır".encode())
                    elif hastalar[hasta_id]['Bağlantı Türü'] == "UDP":
                        self.mesaj_gonder(f"{hasta_id} --> {key}".encode(),
                                        hastalar[hasta_id]['Socket Bilgileri'], "UDP")
                        connect_socket.send(f"{hasta_id} Adlı Hasta Çağırılmıştır".encode())
                    # Randevusuz hastayı listeden çıkar
                    doktorlar_randevusuz_hastalar.pop(0)
                    print(f"{key} Randevusuz Hastayı Çağırdı: {hasta_id}")
                else:
                    # Artık hiç hasta kalmadı - doktorun bağlantısını sonlandır
                    try:
                        connect_socket.send("Bekleyen hasta bulunmamaktadır. Bağlantınız sonlandırılıyor.".encode())
                        print(f"Bekleyen hasta kalmadığı için {key} sistemden çıkarılıyor.")
                        # Doktoru sözlükten çıkarmadan önce bağlantısını kapat
                        connect_socket.close()
                    except Exception as e:
                        print(f"Doktor bağlantısını kapatırken hata: {e}")
                    
                    # Doktoru aktif hastalar ve randevulu hastalar listesinden çıkar
                    if key in doktorlar_aktif_hasta:
                        del doktorlar_aktif_hasta[key]
                    
                    # Doktoru sözlükten çıkar
                    if key in doktorlar:
                        del doktorlar[key]
                    
                    break

    def tum_doktorlara_bildir(self, mesaj):
        print("Tüm doktorlara bildirim: " + mesaj)
        for doktor_key, doktor_value in list(doktorlar.items()):
            try:
                doktor_value['Socket'].send(mesaj.encode())
            except:
                # Bağlantı kapalıysa doktoru listeden çıkar
                if doktor_key in doktorlar:
                    del doktorlar[doktor_key]

    def mesaj_dinle_udp(self):
        while True:
            try:
                data, client_host_port = self.server_socket.recvfrom(buffer_size)
                data_str1 = data.decode()
                data_str2 = data.decode().upper()
            
                if "ROL" in data_str2:
                    rol = data_str2.split(':')
                    if rol[1] == "HASTA":
                        if len(doktorlar) == 0:
                            print("Sistemde Henüz Doktor Kayıtlı Değildir. Sisteme Dahil Olamazsınız.")
                            self.server_socket.sendto("BAĞLANTIYI SONLANDIR".encode(),client_host_port)
                        else:                            
                            hastalar[f"Hasta{len(hastalar)+1}"] = {"Socket Bilgileri":client_host_port,"Bağlantı Türü":"UDP"}
                            self.server_socket.sendto(f"Sayın Hasta{len(hastalar)} Hoşgeldiniz".encode(),client_host_port)

                            if (len(hastalar)) <= 3:
                                doktor_numarasi = random.randint(1,len(doktorlar))
                                doktorlar_randevulu_hastalar[f"Doktor{doktor_numarasi}"].append(f"Hasta{len(hastalar)}")
                                print(f"# # # # # Hasta{len(hastalar)} Doktor{doktor_numarasi} Hastası Olarak Atandı")
                            else:
                                doktorlar_randevusuz_hastalar.append(f"Hasta{len(hastalar)}")
                                self.server_socket.sendto(f"Sayın Hasta{len(hastalar)} Randevusuz Hasta Olduğunuz İçin Bekleyeceksiniz.".encode(),client_host_port)

                            self.doktorlara_yazi_yaz(client_host_port)
                            
                            print("="*100)
                            print("\t"*3,end="")
                            print("===== Sisteme Yeni Bir Kullanıcı Bağlandı =====")
                            print("\t"*5,end="")
                            print("DOKTORLAR")
                            for key,value in doktorlar.items():
                                print(f"{key} --> Socket Bilgisi: {value['Socket Bilgileri']}\tBağlantı Türü: {value['Bağlantı Türü']}")
                            print("\t"*5,end="")
                            print("HASTALAR")
                            for key,value in hastalar.items():
                                print(f"{key} --> Socket Bilgisi: {value['Socket Bilgileri']}\tBağlantı Türü: {value['Bağlantı Türü']}")
                            print("="*100)
                
                # Hasta yanıtları
                if "RANDEVUSUNU KABUL ETTİ" in data_str1 or "RANDEVUSUNU KABUL ETMEDİ" in data_str1:

                    parts = data_str1.split("-->")
                
                    hasta = parts[0].strip()
                    doktor = parts[1].strip()
                    
                    # Doktor bilgisini bul
                    if doktor in doktorlar:
                        # Doktorun socket'i üzerinden mesajı ilet
                        mesaj = ""
                        if "RANDEVUSUNU KABUL ETTİ" in data_str1:
                            mesaj = f"{hasta} {doktor} Randevusu Kabul Etmiştir. Gelmektedir ...."
                            # Kabul eden hastayı aktif hasta yap
                            doktorlar_aktif_hasta[doktor] = hasta
                        else:
                            mesaj = f"{hasta} {doktor} Kabul Etmemiştir. Gelmemektedir. Sıradaki Hasta Otomatik Olarak Çağırılmaktadır."

                            # Randevuyu reddeden hasta için bağlantı kesilecek
                            if hasta in hastalar:
                                try:
                                    if hastalar[hasta]['Bağlantı Türü'] == "UDP":
                                        self.mesaj_gonder("Randevuya gelmediğiniz için bağlantınız sonlandırılıyor.".encode(),
                                                        hastalar[hasta]['Socket Bilgileri'], "UDP")
                                    # Hastayı listeden çıkar
                                    print(f"{hasta} randevuyu reddetti ve ayrıldı.")
                                    del hastalar[hasta]
                                except Exception as e:
                                    print(f"Hasta bağlantısını sonlandırırken hata oluştu: {e}")

                            # Hastayı doktorun listesinden çıkar
                            if hasta in doktorlar_randevulu_hastalar[doktor]:
                                doktorlar_randevulu_hastalar[doktor].remove(hasta)
                            
                            # Doktor nesnesinde socket varsa ve geçerliyse sıradaki hastayı çağır
                            try:
                                if 'Socket' in doktorlar[doktor]:
                                    self.siradaki_hasta(doktorlar[doktor]['Socket'], doktorlar[doktor]['Socket Bilgileri'])
                            except Exception as e:
                                print(f"Doktor {doktor} için siradaki_hasta fonksiyonu çağrılırken hata: {e}")
                        
                        # Doktorun socket'i üzerinden mesajı ilet 
                        try:
                            if 'Socket' in doktorlar[doktor]:
                                doktorlar[doktor]['Socket'].send(mesaj.encode())
                        except OSError as e:
                            if e.errno == 9:  # Bad file descriptor
                                print(f"Doktor {doktor} soketi kapalı, mesaj iletilemedi.")
                            else:
                                raise
                        except Exception as e:
                            print(f"Doktora mesaj gönderirken hata: {e}")
                    else:
                        print(f"Hata: {doktor} bulunamadı!")
            
            except Exception as e:
                print(f"UDP Dinleme Sırasında Hata Oluştu: {e}")
                import traceback
                traceback.print_exc()

    def mesaj_dinle_tcp_socket(self, connect_socket):
        try:
            while 1:
                try:
                    data = connect_socket.recv(buffer_size).decode()
                    
                    if "RANDEVUSUNU KABUL ETTİ" in data:
                        data_ = data.split("-->")
                        doktor_id = data_[1].strip()
                        hasta_id = data_[0].strip()
                        # Doğru doktorun socket nesnesini bulup ona mesaj gönder
                        if doktor_id in doktorlar:
                            try:
                                doktorlar[doktor_id]['Socket'].send(f"{hasta_id} {doktor_id} Randevusu Kabul Etmiştir. Gelmektedir .".encode())
                                # Kabul eden hastayı aktif hasta yap
                                doktorlar_aktif_hasta[doktor_id] = hasta_id
                            except Exception as e:
                                print(f"Doktora mesaj gönderirken hata: {e}")
                            
                    if "RANDEVUSUNU KABUL ETMEDİ" in data:
                        data_ = data.split("-->")
                        doktor_id = data_[1].strip()
                        hasta_id = data_[0].strip()
                        # Doğru doktorun socket nesnesini bulup ona mesaj gönder
                        if doktor_id in doktorlar:
                            try:
                                doktorlar[doktor_id]['Socket'].send(f"{hasta_id} {doktor_id} Kabul Etmemiştir. Gelmemektedir. Sıradaki Hasta Otomatik Olarak Çağırılmaktadır".encode())
                            except Exception as e:
                                print(f"Doktora mesaj gönderirken hata: {e}")
                            
                            # Randevuyu reddeden hasta için bağlantı kesilecek
                            if hasta_id in hastalar:
                                try:
                                    hastalar[hasta_id]['Socket'].send("Randevuya gelmediğiniz için bağlantınız sonlandırılıyor.".encode())
                                    hastalar[hasta_id]['Socket'].close()
                                    # Hastayı listeden çıkar
                                    print(f"{hasta_id} randevuyu reddetti ve ayrıldı.")
                                    del hastalar[hasta_id]
                                except Exception as e:
                                    print(f"Hasta bağlantısını sonlandırırken hata oluştu: {e}")

                            # Hastayı doktorun listesinden çıkar
                            if hasta_id in doktorlar_randevulu_hastalar[doktor_id]:
                                doktorlar_randevulu_hastalar[doktor_id].remove(hasta_id)
                                
                            try:
                                self.siradaki_hasta(doktorlar[doktor_id]['Socket'],doktorlar[doktor_id]['Socket Bilgileri'])
                            except Exception as e:
                                print(f"Doktor {doktor_id} için siradaki_hasta fonksiyonu çağrılırken hata: {e}")
                        
                except socket.error as e:
                    if e.errno == 9:  # Bad file descriptor
                        print("Soket bağlantısı kapandı, dinleme sonlandırılıyor.")
                    else:
                        print(f"TCP soket dinleme hatası: {e}")
                    break
                except Exception as e:
                    print(f"Genel hata: {e}")
                    break
        except Exception as e:
            print(f"Mesaj dinleme thread'inde hata: {e}")

    def mesaj_dinle_tcp(self):
        try:
            while True:
                connect_socket, client_host_port = self.server_socket.accept()
                data = connect_socket.recv(buffer_size).decode().upper()

                if "ROL" in data:
                    rol = data.split(':')
                    threading.Thread(target=self.mesaj_dinle_tcp_socket,args=(connect_socket,),daemon=True).start()
                    if rol[1] == "DOKTOR":
                        threading.Thread(target=self.message_handle_doktor,args=(connect_socket,client_host_port),daemon=True).start()
                        doktorlar[f"Doktor{len(doktorlar)+1}"] = {"Socket Bilgileri":client_host_port,"Socket":connect_socket,"Bağlantı Türü":"TCP"}
                        doktorlar_randevulu_hastalar[f"Doktor{len(doktorlar)}"] = []
                        doktorlar_aktif_hasta[f"Doktor{len(doktorlar)}"] = None  # Doktorun aktif hastası yok
                    elif rol[1] == "HASTA":
                        if len(doktorlar) == 0:
                            print("Sistemde Henüz Doktor Kayıtlı Değildir. Sisteme Dahil Olamazsınız.")
                            connect_socket.send("BAĞLANTIYI SONLANDIR".encode())
                        else:
                            hastalar[f"Hasta{len(hastalar)+1}"] = {"Socket Bilgileri":client_host_port,"Socket":connect_socket,"Bağlantı Türü":"TCP"}
                            connect_socket.send(f"Sayın Hasta{len(hastalar)} Hoşgeldiniz".encode())                            
                            
                            if (len(hastalar)) <= 3:
                                doktor_numarasi = random.randint(1,len(doktorlar))
                                doktorlar_randevulu_hastalar[f"Doktor{doktor_numarasi}"].append(f"Hasta{len(hastalar)}")
                                print(f"# # # # # Hasta{len(hastalar)} Doktor{doktor_numarasi} Hastası Olarak Atandı")
                            else:
                                doktorlar_randevusuz_hastalar.append(f"Hasta{len(hastalar)}")
                                connect_socket.send(f"Sayın Hasta{len(hastalar)} Randevusuz Hasta Olduğunuz İçin Bekleyeceksiniz.".encode())

                            self.doktorlara_yazi_yaz(client_host_port)
                
                    print("="*100)
                    print("\t"*3,end="")
                    print("===== Sisteme Yeni Bir Kullanıcı Bağlandı =====")
                    print("\t"*5,end="")
                    print("DOKTORLAR")
                    for key,value in doktorlar.items():
                        print(f"{key} --> Socket Bilgisi: {value['Socket Bilgileri']}\tBağlantı Türü: {value['Bağlantı Türü']}")
                    print("\t"*5,end="")
                    print("HASTALAR")
                    for key,value in hastalar.items():
                        print(f"{key} --> Socket Bilgisi: {value['Socket Bilgileri']}\tBağlantı Türü: {value['Bağlantı Türü']}")
                    print("="*100)    
                
        except Exception as e:
            print(f"TCP Dinleme Sırasında Hata Oluştu: {e}")

    def mesaj_gonder(self,message,destination,baglanti_türü):
        try:
            if baglanti_türü == "TCP":
                destination.send(message)
            elif baglanti_türü == "UDP":
                if self.server_tipi == "UDP":
                   self.server_socket.sendto(message,destination)
                else:
                   Server_UDP.server_socket.sendto(message,destination)
        except Exception as e:
            print(f"Mesaj gönderirken hata: {e}")
        
    def message_handle_doktor(self, connect_socket, client_host_port):
        try:
            while 1:
                try:
                    data = connect_socket.recv(buffer_size).decode().upper()
                    if "NEXT" in data:
                        self.siradaki_hasta(connect_socket, client_host_port)
                except socket.error as e:
                    if e.errno == 9:  # Bad file descriptor
                        print("Doktor bağlantısı kapandı.")
                    break
                except Exception as e:
                    print(f"Doktor mesaj işleme hatası: {e}")
                    break

        except Exception as e:
            print(f"Mesaj Yakalama Sırasında Hata Alındı: {e}")
            
    def server_sonlandir(self):
        self.server_socket.close()
        print("Server Sonlandırıldı")

    def doktorlara_yazi_yaz(self,client_host_port):
        for key,value in doktorlar.items():
            try:
                value['Socket'].send(f"Sisteme Yeni Hasta Eklendi --> Hasta{len(hastalar)} -- Socket Bilgileri: {client_host_port}".encode())
            except Exception as e:
                print(f"Doktora bilgi mesajı gönderirken hata: {e}")

Server_TCP = Server(server_tipi="TCP")
Server_UDP = Server(server_tipi="UDP")
while 1:
    True