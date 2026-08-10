import sys
import socket
import threading
import time
import os

host = "127.0.0.1"
tcp_port = 7777
udp_port = 8888
buffer_size = 1024

istemci_tipi = sys.argv[1].upper()
istemci_baglanti_talebi = sys.argv[2].upper()

if istemci_tipi == "DOKTOR" and istemci_baglanti_talebi == "UDP":
    istemci_baglanti_talebi = "TCP"
    print("Doktorlar Sadece TCP Bağlantı Talebinde Bulunabilir. UDP Yerine TCP Portu Açılmıştır.")

class Client:    
    def __init__(self):
        self.baglanti_durumu = 1
        try:
            if istemci_baglanti_talebi == "TCP":
                self.socket = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
                self.socket.connect((host,tcp_port))
            elif istemci_baglanti_talebi == "UDP":
                self.socket = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
                
            self.mesaj_gonder(f"ROL:{istemci_tipi}")        
            threading.Thread(target=self.mesaj_al, daemon=True).start()
        except Exception as e:
            print(f"Bağlantı hatası: {e}")
            self.baglanti_durumu = 0
    
    def mesaj_gonder(self,message):
        try:
            if istemci_baglanti_talebi == "UDP":
                self.socket.sendto(message.encode(),(host,udp_port))
            elif istemci_baglanti_talebi == "TCP":
                self.socket.send(message.encode())
        except Exception as e:
            print(f"Mesaj gönderirken hata: {e}")
            self.baglanti_durumu = 0
    
    def mesaj_al(self):
        if istemci_baglanti_talebi == "UDP":
            while self.baglanti_durumu:
                try:
                    message, _ = self.socket.recvfrom(buffer_size)
                    message = message.decode()
                    
                    # Geçmiş olsun mesajı algılandığında bağlantıyı sonlandır
                    if "Geçmiş olsun" in message:
                        print(message)
                        self.socket.close()
                        self.baglanti_durumu = 0
                        print("Muayeneniz tamamlandı. İyi günler!")
                        os._exit(0)  # Programı tamamen sonlandır
                        break
                    
                    # Randevuya gelmediği durumunda bağlantı sonlandırılıyor
                    if "Randevuya gelmediğiniz için" in message:
                        print(message)
                        self.socket.close()
                        self.baglanti_durumu = 0
                        os._exit(0)  # Programı tamamen sonlandır
                        break
                        
                    if "Adlı Hasta Çağırılmıştır" in message:
                        print(message)

                    if "-->" in message and istemci_tipi == "HASTA":
                        data = message.split("-->")
                        print(f"{data[1]} Sizi Randevuya Çağırıyor. Randevuyu Kabul Etmek İçin 10 saniye içinde 'OK' yazınız")
                        
                        # Paralel bir thread başlat, kullanıcı girişini non-blocking olarak almak için
                        user_input = [None]
                        input_received = [False]
                        
                        def get_user_input():
                            user_input[0] = input().upper()
                            input_received[0] = True
                        
                        # Kullanıcı girişi için thread başlat
                        input_thread = threading.Thread(target=get_user_input)
                        input_thread.daemon = True
                        input_thread.start()
                        
                        # 10 saniye bekle veya kullanıcı girişi gelene kadar
                        start_time = time.time()
                        while time.time() - start_time < 10 and not input_received[0]:
                            time.sleep(0.1)  
                        
                        if input_received[0] and user_input[0] == "OK":
                            print(f"{data[0]} {data[1]} Randevusunu Kabul Etti")
                            cevap_mesaji = f"{data[0].strip()} --> {data[1].strip()} --> RANDEVUSUNU KABUL ETTİ"
                            self.socket.sendto(cevap_mesaji.encode(), (host, udp_port))
                        else:
                            print(f"{data[0]} Olarak {data[1]} Randevusunu Kabul Etmediniz. Sistemden Çıkartılıyorsunuz.")
                            cevap_mesaji = f"{data[0].strip()} --> {data[1].strip()} --> RANDEVUSUNU KABUL ETMEDİ"
                            self.socket.sendto(cevap_mesaji.encode(), (host, udp_port))

                    if message == "BAĞLANTIYI SONLANDIR" or "Sistemde bekleyen hasta kalmadı" in message:
                        print("Bağlantı Sonlandırılıyor...")
                        self.socket.close()
                        self.baglanti_durumu = 0
                        os._exit(0)  # Programı tamamen sonlandır
                        break
                    print(message)

                except Exception as e:
                    print(f"UDP mesaj alırken hata: {e}")
                    self.baglanti_durumu = 0
                    os._exit(0)  # Hata durumunda da programı sonlandır
                    break

        elif istemci_baglanti_talebi == "TCP":
            try:
                while self.baglanti_durumu:
                    try:
                        message = self.socket.recv(buffer_size).decode()
                        
                        # Geçmiş olsun mesajı algılandığında bağlantıyı sonlandır
                        if "Geçmiş olsun" in message and istemci_tipi == "HASTA":
                            print(message)
                            self.socket.close()
                            self.baglanti_durumu = 0
                            print("Muayeneniz tamamlandı. İyi günler!")
                            os._exit(0)  # Programı tamamen sonlandır
                            break
                        
                        # Randevuyu reddetme durumunda bağlantı sonlandırılıyor
                        if "Randevuya gelmediğiniz için" in message:
                            print(message)
                            self.socket.close()
                            self.baglanti_durumu = 0
                            os._exit(0)  # Programı tamamen sonlandır
                            break
                        
                        # Bekleyen hasta yok ve bağlantı sonlandırılıyor mesajı 
                        if "Bekleyen hasta bulunmamaktadır. Bağlantınız sonlandırılıyor" in message and istemci_tipi == "DOKTOR":
                            print(message)
                            self.socket.close()
                            self.baglanti_durumu = 0
                            print("Tüm hastalar tamamlandı. Program sonlandırılıyor...")
                            os._exit(0)  # Programı tamamen sonlandır
                            break
                            
                        # Sistemde hasta kalmadı mesajı
                        if "Sistemde bekleyen hasta kalmadı" in message:
                            print(message)
                            self.socket.close()
                            self.baglanti_durumu = 0
                            os._exit(0)  # Programı tamamen sonlandır
                            break
                            
                        if "Adlı Hasta Çağırılmıştır" in message:
                            print(message)
                            continue
                            
                        if "-->" in message and istemci_tipi == "HASTA":
                            data = message.split("-->")
                            print(f"{data[1]} Sizi Randevuya Çağırıyor. Randevuyu Kabul Etmek İçin 10 saniye içinde 'OK' yazınız")
                            
                            # Paralel bir thread başlat, kullanıcı girişini non-blocking olarak almak için
                            user_input = [None] 
                            input_received = [False]
                            
                            def get_user_input():
                                user_input[0] = input().upper()
                                input_received[0] = True
                            
                            # Kullanıcı girişi için thread başlat
                            input_thread = threading.Thread(target=get_user_input)
                            input_thread.daemon = True
                            input_thread.start()
                            
                            # 10 saniye bekle veya kullanıcı girişi gelene kadar
                            start_time = time.time()
                            while time.time() - start_time < 10 and not input_received[0]:
                                time.sleep(0.1)  
                            
                            if input_received[0] and user_input[0] == "OK":
                                print(f"{data[0]} {data[1]} Randevusunu Kabul Etti")
                                self.socket.send(f"{data[0].strip()} --> {data[1].strip()} --> RANDEVUSUNU KABUL ETTİ".encode())
                            else:
                                print(f"{data[0]} Olarak {data[1]} Randevusunu Kabul Etmediniz. Sistemden Çıkartılıyorsunuz.")
                                self.socket.send(f"{data[0].strip()} --> {data[1].strip()} --> RANDEVUSUNU KABUL ETMEDİ".encode())

                        if message == "BAĞLANTIYI SONLANDIR":
                            print("Bağlantı Sonlandırılıyor...")
                            self.socket.close()
                            self.baglanti_durumu = 0
                            os._exit(0)  # Programı tamamen sonlandır
                            break
                        print(message)
                    except socket.error as e:
                        if e.errno == 9:  # Bad file descriptor
                            print("Soket bağlantısı kapandı.")
                        else:
                            print(f"TCP soket hatası: {e}")
                        self.baglanti_durumu = 0
                        os._exit(0)  # Soket hatası durumunda programı sonlandır
                        break
                    except Exception as e:
                        print(f"Mesaj alınırken hata: {e}")
                        self.baglanti_durumu = 0
                        os._exit(0)  # Herhangi bir hata durumunda programı sonlandır
                        break
            except Exception as e:
                print(f"TCP mesaj döngüsünde hata: {e}")
                self.baglanti_durumu = 0
                os._exit(0)  # Hata durumunda programı sonlandır

    def baglanti_durumu_kontrol(self):
        return self.baglanti_durumu
    
    def hasta_cagir(self):
        try:
            self.mesaj_gonder("NEXT")
        except socket.error:
            print("Bağlantı kapandı, hasta çağrılamıyor.")
            self.baglanti_durumu = 0
            os._exit(0)  # Bağlantı hatası durumunda programı sonlandır
    
    def socket_sonlandir(self):
        try:
            self.socket.close()
        except:
            pass
        self.baglanti_durumu = 0

try:
    kisi = Client()
    while 1:
        if not kisi.baglanti_durumu_kontrol():
            print("Bağlantı sonlandı. Çıkılıyor...")
            os._exit(0)  # Bağlantı durumu false ise programı sonlandır
            break    
        if istemci_tipi == "DOKTOR":
            print("===== Hasta Kabul Etmek İçin 'Hasta Kabul' Yazınız =====")
            input_ = input().upper()
            if input_ == "HASTA KABUL":
                kisi.hasta_cagir()
            else:
                continue
except KeyboardInterrupt:
    print("\nProgram kullanıcı tarafından sonlandırıldı.")
    try:
        kisi.socket_sonlandir()
    except:
        pass
    os._exit(0)
except Exception as e:
    print(f"Ana program döngüsünde hata: {e}")
    try:
        kisi.socket_sonlandir()
    except:
        pass
    os._exit(0)