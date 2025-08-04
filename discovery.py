
import socket
import threading
import time
import json
import struct
import platform

class DescobertaAutomatica:
    """Classe para descoberta automática de clientes na rede"""
    
    def __init__(self, porta_broadcast=5001, intervalo_descoberta=30):
        self.porta_broadcast = porta_broadcast
        self.intervalo_descoberta = intervalo_descoberta
        self.executando = False
        self.clientes_descobertos = {}
        self.socket_broadcast = None
        self.socket_listen = None
        
    def _enviar_broadcast(self):
        """Envia pacotes de broadcast para descobrir clientes"""
        try:
            # Cria socket UDP para broadcast
            self.socket_broadcast = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket_broadcast.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            
            # Mensagem de descoberta
            mensagem = {
                'tipo': 'descoberta',
                'servidor': platform.node(),
                'timestamp': time.time()
            }
            
            dados = json.dumps(mensagem).encode('utf-8')
            
            # Envia broadcast para toda a rede
            endereco_broadcast = '<broadcast>'
            self.socket_broadcast.sendto(dados, (endereco_broadcast, self.porta_broadcast))
            
            print(f"📡 Broadcast enviado na porta {self.porta_broadcast}")
            
        except Exception as e:
            print(f"❌ Erro ao enviar broadcast: {e}")
    
    def _escutar_respostas(self):
        """Escuta respostas dos clientes"""
        try:
            # Cria socket para escutar respostas
            self.socket_listen = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket_listen.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket_listen.bind(('', self.porta_broadcast))
            self.socket_listen.settimeout(5)  # Timeout de 5 segundos
            
            while self.executando:
                try:
                    dados, endereco = self.socket_listen.recvfrom(1024)
                    self._processar_resposta(dados, endereco)
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.executando:
                        print(f"❌ Erro ao receber resposta: {e}")
                        
        except Exception as e:
            print(f"❌ Erro ao escutar respostas: {e}")
    
    def _processar_resposta(self, dados, endereco):
        """Processa resposta de um cliente"""
        try:
            resposta = json.loads(dados.decode('utf-8'))
            
            if resposta.get('tipo') == 'resposta_descoberta':
                cliente_info = {
                    'hostname': resposta.get('hostname', 'Desconhecido'),
                    'ip': endereco[0],
                    'porta': resposta.get('porta', 5000),
                    'sistema': resposta.get('sistema', 'Desconhecido'),
                    'timestamp': time.time()
                }
                
                self.clientes_descobertos[endereco[0]] = cliente_info
                print(f"✅ Cliente descoberto: {cliente_info['hostname']} ({endereco[0]})")
                
        except Exception as e:
            print(f"❌ Erro ao processar resposta: {e}")
    
    def _loop_descoberta(self):
        """Loop principal de descoberta"""
        while self.executando:
            try:
                # Envia broadcast
                self._enviar_broadcast()
                
                # Aguarda respostas por um tempo
                time.sleep(10)
                
                # Aguarda próximo ciclo
                time.sleep(self.intervalo_descoberta - 10)
                
            except Exception as e:
                print(f"❌ Erro no loop de descoberta: {e}")
                time.sleep(5)
    
    def iniciar(self):
        """Inicia o processo de descoberta automática"""
        print("🔍 Iniciando descoberta automática de clientes...")
        
        self.executando = True
        
        # Thread para enviar broadcasts
        thread_broadcast = threading.Thread(target=self._loop_descoberta)
        thread_broadcast.daemon = True
        thread_broadcast.start()
        
        # Thread para escutar respostas
        thread_listen = threading.Thread(target=self._escutar_respostas)
        thread_listen.daemon = True
        thread_listen.start()
        
        print("✅ Descoberta automática iniciada")
    
    def parar(self):
        """Para o processo de descoberta"""
        self.executando = False
        
        if self.socket_broadcast:
            self.socket_broadcast.close()
        
        if self.socket_listen:
            self.socket_listen.close()
        
        print("🛑 Descoberta automática parada")
    
    def obter_clientes(self):
        """Retorna lista de clientes descobertos"""
        return self.clientes_descobertos.copy()

class ClienteDescoberta:
    """Classe para responder a broadcasts de descoberta"""
    
    def __init__(self, porta_broadcast=5001, porta_servidor=5000):
        self.porta_broadcast = porta_broadcast
        self.porta_servidor = porta_servidor
        self.executando = False
        self.socket_listen = None
        
    def _escutar_broadcasts(self):
        """Escuta broadcasts de descoberta"""
        try:
            self.socket_listen = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket_listen.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket_listen.bind(('', self.porta_broadcast))
            
            while self.executando:
                try:
                    dados, endereco = self.socket_listen.recvfrom(1024)
                    self._responder_descoberta(dados, endereco)
                except Exception as e:
                    if self.executando:
                        print(f"❌ Erro ao receber broadcast: {e}")
                        
        except Exception as e:
            print(f"❌ Erro ao escutar broadcasts: {e}")
    
    def _responder_descoberta(self, dados, endereco):
        """Responde a um broadcast de descoberta"""
        try:
            mensagem = json.loads(dados.decode('utf-8'))
            
            if mensagem.get('tipo') == 'descoberta':
                # Cria resposta
                resposta = {
                    'tipo': 'resposta_descoberta',
                    'hostname': platform.node(),
                    'porta': self.porta_servidor,
                    'sistema': platform.system(),
                    'timestamp': time.time()
                }
                
                dados_resposta = json.dumps(resposta).encode('utf-8')
                
                # Envia resposta
                socket_resposta = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                socket_resposta.sendto(dados_resposta, endereco)
                socket_resposta.close()
                
                print(f"📡 Respondido a descoberta de {endereco[0]}")
                
        except Exception as e:
            print(f"❌ Erro ao responder descoberta: {e}")
    
    def iniciar(self):
        """Inicia o cliente de descoberta"""
        print("🔍 Iniciando cliente de descoberta...")
        
        self.executando = True
        
        # Thread para escutar broadcasts
        thread_listen = threading.Thread(target=self._escutar_broadcasts)
        thread_listen.daemon = True
        thread_listen.start()
        
        print("✅ Cliente de descoberta iniciado")
    
    def parar(self):
        """Para o cliente de descoberta"""
        self.executando = False
        
        if self.socket_listen:
            self.socket_listen.close()
        
        print("🛑 Cliente de descoberta parado")

if __name__ == "__main__":
    # Teste do módulo
    import argparse
    
    parser = argparse.ArgumentParser(description='Módulo de Descoberta Automática')
    parser.add_argument('--modo', choices=['servidor', 'cliente'], required=True,
                       help='Modo de operação')
    parser.add_argument('--porta-broadcast', type=int, default=5001,
                       help='Porta para broadcast (padrão: 5001)')
    parser.add_argument('--porta-servidor', type=int, default=5000,
                       help='Porta do servidor (padrão: 5000)')
    
    args = parser.parse_args()
    
    if args.modo == 'servidor':
        descoberta = DescobertaAutomatica(args.porta_broadcast)
        try:
            descoberta.iniciar()
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            descoberta.parar()
    else:
        cliente = ClienteDescoberta(args.porta_broadcast, args.porta_servidor)
        try:
            cliente.iniciar()
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            cliente.parar()