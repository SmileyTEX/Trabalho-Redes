import socket
import threading
import json
import time
import hashlib
import hmac
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import os
import sys

class ServidorRede:
    """Classe principal do servidor que gerencia a comunicação com clientes"""
    
    def __init__(self, host='0.0.0.0', porta=5000):
        self.host = host
        self.porta = porta
        self.clientes = {}  # {endereco: dados_cliente}
        self.chave_criptografia = self._gerar_chave()
        self.cipher_suite = Fernet(self.chave_criptografia)
        self.socket_servidor = None
        self.executando = False
        
    def _gerar_chave(self):
        """Gera uma chave de criptografia"""
        return Fernet.generate_key()
    
    def _criptografar(self, dados):
        """Criptografa dados usando Fernet"""
        if isinstance(dados, str):
            dados = dados.encode('utf-8')
        return self.cipher_suite.encrypt(dados)
    
    def _descriptografar(self, dados_criptografados):
        """Descriptografa dados usando Fernet"""
        return self.cipher_suite.decrypt(dados_criptografados)
    
    def _calcular_hash(self, dados):
        """Calcula hash SHA-256 dos dados"""
        return hashlib.sha256(dados).hexdigest()
    
    def _verificar_integridade(self, dados, hash_recebido):
        """Verifica a integridade dos dados"""
        hash_calculado = self._calcular_hash(dados)
        return hmac.compare_digest(hash_calculado, hash_recebido)
    
    def iniciar(self):
        """Inicia o servidor"""
        try:
            self.socket_servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket_servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket_servidor.bind((self.host, self.porta))
            self.socket_servidor.listen(5)
            self.executando = True
            
            print(f"🚀 Servidor iniciado em {self.host}:{self.porta}")
            print(f"🔑 Chave de criptografia: {base64.b64encode(self.chave_criptografia).decode()}")
            print("📡 Aguardando conexões de clientes...")
            
            # Thread para descoberta automática de clientes
            thread_descoberta = threading.Thread(target=self._descoberta_automatica)
            thread_descoberta.daemon = True
            thread_descoberta.start()
            
            # Thread para interface do usuário
            thread_interface = threading.Thread(target=self._interface_usuario)
            thread_interface.daemon = True
            thread_interface.start()
            
            while self.executando:
                try:
                    cliente_socket, endereco = self.socket_servidor.accept()
                    thread_cliente = threading.Thread(
                        target=self._gerenciar_cliente, 
                        args=(cliente_socket, endereco)
                    )
                    thread_cliente.daemon = True
                    thread_cliente.start()
                except Exception as e:
                    if self.executando:
                        print(f"❌ Erro ao aceitar conexão: {e}")
                        
        except Exception as e:
            print(f"❌ Erro ao iniciar servidor: {e}")
        finally:
            self.parar()
    
    def _descoberta_automatica(self):
        """Realiza descoberta automática de clientes na rede"""
        print("🔍 Iniciando descoberta automática de clientes...")
        
        # Simula descoberta automática - em um ambiente real, usaria broadcast/multicast
        while self.executando:
            try:
                # Aqui você implementaria a lógica real de descoberta
                # Por exemplo, enviando pacotes de broadcast na rede
                time.sleep(30)  # Verifica a cada 30 segundos
            except Exception as e:
                print(f"❌ Erro na descoberta automática: {e}")
    
    def _gerenciar_cliente(self, cliente_socket, endereco):
        """Gerencia a comunicação com um cliente específico"""
        print(f"✅ Cliente conectado: {endereco}")
        
        try:
            # Envia chave de criptografia para o cliente
            cliente_socket.send(self.chave_criptografia)
            
            while self.executando:
                try:
                    # Recebe dados criptografados
                    dados_criptografados = cliente_socket.recv(4096)
                    if not dados_criptografados:
                        break
                    
                    # Descriptografa dados
                    dados_json = self._descriptografar(dados_criptografados)
                    dados = json.loads(dados_json.decode('utf-8'))
                    
                    # Processa os dados recebidos
                    self._processar_dados_cliente(endereco, dados)
                    
                except Exception as e:
                    print(f"❌ Erro ao processar dados do cliente {endereco}: {e}")
                    break
                    
        except Exception as e:
            print(f"❌ Erro na comunicação com cliente {endereco}: {e}")
        finally:
            if endereco in self.clientes:
                del self.clientes[endereco]
            cliente_socket.close()
            print(f"🔌 Cliente desconectado: {endereco}")
    
    def _processar_dados_cliente(self, endereco, dados):
        """Processa os dados recebidos de um cliente"""
        self.clientes[endereco] = dados
        print(f"📊 Dados atualizados do cliente {endereco}")
    
    def _interface_usuario(self):
        """Interface de usuário para interação com o servidor"""
        while self.executando:
            try:
                print("\n" + "="*50)
                print("🎛️  INTERFACE DO SERVIDOR")
                print("="*50)
                print("1. Listar todos os clientes")
                print("2. Detalhar cliente específico")
                print("3. Mostrar estatísticas consolidadas")
                print("4. Sair")
                print("-"*50)
                
                opcao = input("Escolha uma opção: ").strip()
                
                if opcao == "1":
                    self._listar_clientes()
                elif opcao == "2":
                    self._detalhar_cliente()
                elif opcao == "3":
                    self._mostrar_estatisticas()
                elif opcao == "4":
                    self.executando = False
                    break
                else:
                    print("❌ Opção inválida!")
                    
            except KeyboardInterrupt:
                self.executando = False
                break
            except Exception as e:
                print(f"❌ Erro na interface: {e}")
    
    def _listar_clientes(self):
        """Lista todos os clientes conectados"""
        if not self.clientes:
            print("📭 Nenhum cliente conectado")
            return
        
        print(f"\n📋 CLIENTES CONECTADOS ({len(self.clientes)}):")
        print("-" * 60)
        
        for i, (endereco, dados) in enumerate(self.clientes.items(), 1):
            hostname = dados.get('hostname', 'Desconhecido')
            print(f"{i}. {hostname} ({endereco[0]}:{endereco[1]})")
    
    def _detalhar_cliente(self):
        """Mostra detalhes de um cliente específico"""
        if not self.clientes:
            print("📭 Nenhum cliente disponível para detalhar")
            return
        
        self._listar_clientes()
        
        try:
            escolha = int(input("\nEscolha o número do cliente: ")) - 1
            enderecos = list(self.clientes.keys())
            
            if 0 <= escolha < len(enderecos):
                endereco = enderecos[escolha]
                dados = self.clientes[endereco]
                self._mostrar_detalhes_cliente(endereco, dados)
            else:
                print("❌ Opção inválida!")
        except ValueError:
            print("❌ Entrada inválida!")
    
    def _mostrar_detalhes_cliente(self, endereco, dados):
        """Mostra detalhes completos de um cliente"""
        print(f"\n🔍 DETALHES DO CLIENTE: {dados.get('hostname', 'Desconhecido')}")
        print(f"📍 Endereço: {endereco[0]}:{endereco[1]}")
        print("=" * 60)
        
        # Informações do sistema
        print("💻 INFORMAÇÕES DO SISTEMA:")
        print(f"   • Hostname: {dados.get('hostname', 'N/A')}")
        print(f"   • Sistema Operacional: {dados.get('sistema_operacional', 'N/A')}")
        print(f"   • Arquitetura: {dados.get('arquitetura', 'N/A')}")
        
        # Processadores
        print(f"\n🔧 PROCESSADORES:")
        processadores = dados.get('processadores', [])
        for i, proc in enumerate(processadores, 1):
            print(f"   {i}. {proc.get('nome', 'N/A')}")
            print(f"      Cores: {proc.get('cores', 'N/A')}")
            print(f"      Frequência: {proc.get('frequencia', 'N/A')} MHz")
        
        # Memória RAM
        print(f"\n🧠 MEMÓRIA RAM:")
        ram = dados.get('memoria_ram', {})
        print(f"   • Total: {ram.get('total', 'N/A')} MB")
        print(f"   • Livre: {ram.get('livre', 'N/A')} MB")
        print(f"   • Usada: {ram.get('usada', 'N/A')} MB")
        print(f"   • Percentual usado: {ram.get('percentual_usado', 'N/A')}%")
        
        # Disco
        print(f"\n💾 DISCO:")
        disco = dados.get('disco', {})
        print(f"   • Total: {disco.get('total', 'N/A')} GB")
        print(f"   • Livre: {disco.get('livre', 'N/A')} GB")
        print(f"   • Usado: {disco.get('usado', 'N/A')} GB")
        print(f"   • Percentual usado: {disco.get('percentual_usado', 'N/A')}%")
        
        # Interfaces de rede
        print(f"\n🌐 INTERFACES DE REDE:")
        interfaces = dados.get('interfaces_rede', [])
        for interface in interfaces:
            nome = interface.get('nome', 'N/A')
            ip = interface.get('ip', 'N/A')
            status = "✅ Ativa" if interface.get('ativa', False) else "❌ Desativada"
            print(f"   • {nome}: {ip} ({status})")
        
        # Portas abertas
        print(f"\n🔌 PORTAS ABERTAS:")
        portas = dados.get('portas_abertas', {})
        
        if portas.get('tcp'):
            print("   TCP:")
            for porta, servico in portas['tcp'].items():
                print(f"     • {porta}: {servico}")
        
        if portas.get('udp'):
            print("   UDP:")
            for porta, servico in portas['udp'].items():
                print(f"     • {porta}: {servico}")
    
    def _mostrar_estatisticas(self):
        """Mostra estatísticas consolidadas de todos os clientes"""
        if not self.clientes:
            print("📭 Nenhum cliente disponível para estatísticas")
            return
        
        print(f"\n📊 ESTATÍSTICAS CONSOLIDADAS")
        print(f"📈 Total de clientes: {len(self.clientes)}")
        print("=" * 60)
        
        # Médias de processadores
        total_cores = 0
        total_processadores = 0
        
        # Médias de memória
        total_ram_livre = 0
        total_ram_total = 0
        
        # Médias de disco
        total_disco_livre = 0
        total_disco_total = 0
        
        # Contadores
        interfaces_ativas = 0
        interfaces_desativadas = 0
        total_portas_tcp = 0
        total_portas_udp = 0
        
        for dados in self.clientes.values():
            # Processadores
            for proc in dados.get('processadores', []):
                total_cores += proc.get('cores', 0)
                total_processadores += 1
            
            # Memória
            ram = dados.get('memoria_ram', {})
            total_ram_livre += ram.get('livre', 0)
            total_ram_total += ram.get('total', 0)
            
            # Disco
            disco = dados.get('disco', {})
            total_disco_livre += disco.get('livre', 0)
            total_disco_total += disco.get('total', 0)
            
            # Interfaces
            for interface in dados.get('interfaces_rede', []):
                if interface.get('ativa', False):
                    interfaces_ativas += 1
                else:
                    interfaces_desativadas += 1
            
            # Portas
            portas = dados.get('portas_abertas', {})
            total_portas_tcp += len(portas.get('tcp', {}))
            total_portas_udp += len(portas.get('udp', {}))
        
        # Calcula médias
        if total_processadores > 0:
            media_cores = total_cores / total_processadores
            print(f"🔧 Média de cores por processador: {media_cores:.1f}")
        
        if len(self.clientes) > 0:
            media_ram_livre = total_ram_livre / len(self.clientes)
            media_ram_total = total_ram_total / len(self.clientes)
            print(f"🧠 Média de RAM livre: {media_ram_livre:.1f} MB")
            print(f"🧠 Média de RAM total: {media_ram_total:.1f} MB")
            
            media_disco_livre = total_disco_livre / len(self.clientes)
            media_disco_total = total_disco_total / len(self.clientes)
            print(f"💾 Média de disco livre: {media_disco_livre:.1f} GB")
            print(f"💾 Média de disco total: {media_disco_total:.1f} GB")
        
        print(f"🌐 Interfaces ativas: {interfaces_ativas}")
        print(f"🌐 Interfaces desativadas: {interfaces_desativadas}")
        print(f"🔌 Total portas TCP abertas: {total_portas_tcp}")
        print(f"🔌 Total portas UDP abertas: {total_portas_udp}")
    
    def parar(self):
        """Para o servidor"""
        self.executando = False
        if self.socket_servidor:
            self.socket_servidor.close()
        print("🛑 Servidor parado")

if __name__ == "__main__":
    servidor = ServidorRede()
    try:
        servidor.iniciar()
    except KeyboardInterrupt:
        print("\n🛑 Servidor interrompido pelo usuário")
        servidor.parar()