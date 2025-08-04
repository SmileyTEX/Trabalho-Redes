import socket
import json
import time
import threading
import platform
import psutil
import subprocess
import os
import sys
from cryptography.fernet import Fernet
import base64

class ClienteRede:
    """Classe principal do cliente que coleta e envia dados do sistema"""
    
    def __init__(self, servidor_host='localhost', servidor_porta=5000):
        self.servidor_host = servidor_host
        self.servidor_porta = servidor_porta
        self.socket_cliente = None
        self.cipher_suite = None
        self.executando = False
        self.intervalo_atualizacao = 30  # segundos
        
    def conectar_servidor(self):
        """Conecta ao servidor e estabelece comunicação criptografada"""
        try:
            self.socket_cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket_cliente.connect((self.servidor_host, self.servidor_porta))
            
            # Recebe chave de criptografia do servidor
            chave_criptografia = self.socket_cliente.recv(4096)
            self.cipher_suite = Fernet(chave_criptografia)
            
            print(f"✅ Conectado ao servidor {self.servidor_host}:{self.servidor_porta}")
            return True
            
        except Exception as e:
            print(f"❌ Erro ao conectar ao servidor: {e}")
            return False
    
    def _criptografar(self, dados):
        """Criptografa dados antes do envio"""
        if isinstance(dados, str):
            dados = dados.encode('utf-8')
        return self.cipher_suite.encrypt(dados)
    
    def _coletar_informacoes_sistema(self):
        """Coleta informações básicas do sistema"""
        return {
            'hostname': platform.node(),
            'sistema_operacional': platform.system(),
            'arquitetura': platform.machine(),
            'versao_sistema': platform.version()
        }
    
    def _coletar_processadores(self):
        """Coleta informações dos processadores"""
        processadores = []
        
        try:
            # Informações básicas do CPU
            cpu_info = {
                'nome': platform.processor(),
                'cores': psutil.cpu_count(logical=False),
                'cores_logicos': psutil.cpu_count(logical=True),
                'frequencia': psutil.cpu_freq().current if psutil.cpu_freq() else 0,
                'percentual_uso': psutil.cpu_percent(interval=1)
            }
            processadores.append(cpu_info)
            
            # Informações detalhadas por CPU (se disponível)
            if hasattr(psutil, 'cpu_times_percent'):
                cpu_times = psutil.cpu_times_percent()
                cpu_info.update({
                    'usuario': cpu_times.user,
                    'sistema': cpu_times.system,
                    'idle': cpu_times.idle
                })
                
        except Exception as e:
            print(f"⚠️ Erro ao coletar informações do processador: {e}")
            processadores.append({
                'nome': 'Processador desconhecido',
                'cores': 1,
                'cores_logicos': 1,
                'frequencia': 0,
                'percentual_uso': 0
            })
        
        return processadores
    
    def _coletar_memoria_ram(self):
        """Coleta informações da memória RAM"""
        try:
            memoria = psutil.virtual_memory()
            return {
                'total': round(memoria.total / (1024 * 1024)),  # MB
                'disponivel': round(memoria.available / (1024 * 1024)),  # MB
                'livre': round(memoria.free / (1024 * 1024)),  # MB
                'usada': round(memoria.used / (1024 * 1024)),  # MB
                'percentual_usado': round(memoria.percent, 2)
            }
        except Exception as e:
            print(f"⚠️ Erro ao coletar informações da memória: {e}")
            return {
                'total': 0,
                'disponivel': 0,
                'livre': 0,
                'usada': 0,
                'percentual_usado': 0
            }
    
    def _coletar_disco(self):
        """Coleta informações do disco"""
        try:
            # Pega o disco principal (C: no Windows, / no Linux)
            if platform.system() == 'Windows':
                disco_principal = 'C:\\'
            else:
                disco_principal = '/'
            
            uso_disco = psutil.disk_usage(disco_principal)
            
            return {
                'total': round(uso_disco.total / (1024**3), 2),  # GB
                'livre': round(uso_disco.free / (1024**3), 2),   # GB
                'usado': round(uso_disco.used / (1024**3), 2),   # GB
                'percentual_usado': round((uso_disco.used / uso_disco.total) * 100, 2)
            }
        except Exception as e:
            print(f"⚠️ Erro ao coletar informações do disco: {e}")
            return {
                'total': 0,
                'livre': 0,
                'usado': 0,
                'percentual_usado': 0
            }
    
    def _coletar_interfaces_rede(self):
        """Coleta informações das interfaces de rede"""
        interfaces = []
        
        try:
            # Obtém todas as interfaces de rede
            interfaces_rede = psutil.net_if_addrs()
            status_interfaces = psutil.net_if_stats()
            
            for nome_interface, enderecos in interfaces_rede.items():
                interface_info = {
                    'nome': nome_interface,
                    'ip': 'N/A',
                    'mac': 'N/A',
                    'ativa': False
                }
                
                # Verifica se a interface está ativa
                if nome_interface in status_interfaces:
                    interface_info['ativa'] = status_interfaces[nome_interface].isup
                
                # Obtém endereços IP e MAC
                for endereco in enderecos:
                    if endereco.family == socket.AF_INET:  # IPv4
                        interface_info['ip'] = endereco.address
                    elif endereco.family == psutil.AF_LINK:  # MAC
                        interface_info['mac'] = endereco.address
                
                interfaces.append(interface_info)
                
        except Exception as e:
            print(f"⚠️ Erro ao coletar interfaces de rede: {e}")
        
        return interfaces
    
    def _coletar_portas_abertas(self):
        """Coleta informações sobre portas TCP e UDP abertas"""
        portas = {'tcp': {}, 'udp': {}}
        
        try:
            # Portas TCP
            conexoes_tcp = psutil.net_connections(kind='tcp')
            for conexao in conexoes_tcp:
                if conexao.status == 'LISTEN':
                    porta = conexao.laddr.port
                    try:
                        servico = socket.getservbyport(porta)
                    except:
                        servico = 'Desconhecido'
                    portas['tcp'][str(porta)] = servico
            
            # Portas UDP (mais limitado no Windows)
            try:
                conexoes_udp = psutil.net_connections(kind='udp')
                for conexao in conexoes_udp:
                    if conexao.laddr:
                        porta = conexao.laddr.port
                        try:
                            servico = socket.getservbyport(porta, 'udp')
                        except:
                            servico = 'Desconhecido'
                        portas['udp'][str(porta)] = servico
            except:
                # No Windows, pode não conseguir todas as portas UDP
                pass
                
        except Exception as e:
            print(f"⚠️ Erro ao coletar portas abertas: {e}")
        
        return portas
    
    def _coletar_dados_completos(self):
        """Coleta todos os dados do sistema"""
        dados = {}
        
        # Informações básicas do sistema
        dados.update(self._coletar_informacoes_sistema())
        
        # Processadores
        dados['processadores'] = self._coletar_processadores()
        
        # Memória RAM
        dados['memoria_ram'] = self._coletar_memoria_ram()
        
        # Disco
        dados['disco'] = self._coletar_disco()
        
        # Interfaces de rede
        dados['interfaces_rede'] = self._coletar_interfaces_rede()
        
        # Portas abertas
        dados['portas_abertas'] = self._coletar_portas_abertas()
        
        # Timestamp
        dados['timestamp'] = time.time()
        
        return dados
    
    def _enviar_dados(self, dados):
        """Envia dados criptografados para o servidor"""
        try:
            # Converte dados para JSON
            dados_json = json.dumps(dados, ensure_ascii=False)
            
            # Criptografa dados
            dados_criptografados = self._criptografar(dados_json)
            
            # Envia dados
            self.socket_cliente.send(dados_criptografados)
            
            print(f"📤 Dados enviados para o servidor - {time.strftime('%H:%M:%S')}")
            return True
            
        except Exception as e:
            print(f"❌ Erro ao enviar dados: {e}")
            return False
    
    def _loop_principal(self):
        """Loop principal do cliente"""
        while self.executando:
            try:
                # Coleta dados do sistema
                dados = self._coletar_dados_completos()
                
                # Envia dados para o servidor
                if not self._enviar_dados(dados):
                    print("❌ Falha ao enviar dados, tentando reconectar...")
                    if not self.conectar_servidor():
                        break
                    continue
                
                # Aguarda próximo ciclo
                time.sleep(self.intervalo_atualizacao)
                
            except Exception as e:
                print(f"❌ Erro no loop principal: {e}")
                time.sleep(5)  # Aguarda 5 segundos antes de tentar novamente
    
    def iniciar(self):
        """Inicia o cliente"""
        print("🚀 Iniciando cliente de monitoramento...")
        
        if not self.conectar_servidor():
            return
        
        self.executando = True
        
        # Thread para o loop principal
        thread_principal = threading.Thread(target=self._loop_principal)
        thread_principal.daemon = True
        thread_principal.start()
        
        print("✅ Cliente iniciado com sucesso!")
        print(f"📊 Enviando dados a cada {self.intervalo_atualizacao} segundos")
        print("🛑 Pressione Ctrl+C para parar")
        
        try:
            # Mantém o programa rodando
            while self.executando:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Cliente interrompido pelo usuário")
        finally:
            self.parar()
    
    def parar(self):
        """Para o cliente"""
        self.executando = False
        if self.socket_cliente:
            self.socket_cliente.close()
        print("🛑 Cliente parado")

def main():
    """Função principal"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Cliente de Monitoramento de Sistema')
    parser.add_argument('--host', default='localhost', help='Endereço do servidor (padrão: localhost)')
    parser.add_argument('--porta', type=int, default=5000, help='Porta do servidor (padrão: 5000)')
    
    args = parser.parse_args()
    
    cliente = ClienteRede(args.host, args.porta)
    cliente.iniciar()

if __name__ == "__main__":
    main() 