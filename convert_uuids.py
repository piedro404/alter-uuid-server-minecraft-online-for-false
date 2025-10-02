import os
import hashlib
import requests
import nbtlib

# === CONFIGURAÇÕES ===
PLAYER_LIST = 'playerlist.txt'
WORLD_PATH = 'world'  # Caminho do mundo
SUBDIRS = ['playerdata', 'advancements', 'stats', 'cobbledollarsplayerdata', 'cobblemonplayerdata', 'pokedex', 'pokemon/pcstore', 'pokemon/playerpartystore']  # Subpastas a varrer

def format_uuid(uuid_string):
    """Formata UUID adicionando hífens na posição correta."""
    if len(uuid_string) == 32:
        return f"{uuid_string[:8]}-{uuid_string[8:12]}-{uuid_string[12:16]}-{uuid_string[16:20]}-{uuid_string[20:]}"
    return uuid_string

def get_online_uuid(username):
    try:
        r = requests.get(f"https://api.mojang.com/users/profiles/minecraft/{username}")
        if r.status_code == 200:
            uuid_raw = r.json()['id']
            return format_uuid(uuid_raw)
    except Exception as e:
        print(f"[ERRO] Não foi possível obter UUID online de {username}: {e}")
    return None

def get_offline_uuid(username):
    """Gera UUID offline seguindo o padrão exato do Minecraft."""
    import uuid
    import struct
    
    # O Minecraft usa o namespace específico para UUIDs offline
    name_string = f"OfflinePlayer:{username}"
    
    # Gera MD5 hash
    md5_hash = hashlib.md5(name_string.encode('utf-8')).digest()
    
    # Converte para UUID versão 3 (MD5-based)
    # Define os bits de versão (versão 3) e variante (RFC 4122)
    md5_bytes = bytearray(md5_hash)
    md5_bytes[6] = (md5_bytes[6] & 0x0f) | 0x30  # versão 3
    md5_bytes[8] = (md5_bytes[8] & 0x3f) | 0x80  # variante RFC 4122
    
    # Converte para UUID
    uuid_int = struct.unpack('>QQ', bytes(md5_bytes))
    uuid_obj = uuid.UUID(int=(uuid_int[0] << 64) | uuid_int[1])
    
    return str(uuid_obj)

def rename_files(old_uuid, new_uuid):
    for subdir in SUBDIRS:
        path = os.path.join(WORLD_PATH, subdir)
        if not os.path.exists(path):
            continue

        # Lidar com estruturas simples (arquivos diretos na pasta)
        for file in os.listdir(path):
            full_path = os.path.join(path, file)

            # Verifica se o UUID online está no nome do arquivo
            if old_uuid in file:
                new_file = file.replace(old_uuid, new_uuid)
                os.rename(full_path, os.path.join(path, new_file))
                print(f"[OK] Renomeado: {file} -> {new_file}")

            # Verifica se o UUID online está em nome de subpasta
            elif os.path.isdir(full_path) and old_uuid in file:
                new_folder = file.replace(old_uuid, new_uuid)
                os.rename(full_path, os.path.join(path, new_folder))
                print(f"[OK] Pasta renomeada: {file} -> {new_folder}")

        # Lidar com estruturas organizadas por 2 primeiros caracteres (ex: cobblemonplayerdata)
        old_prefix = old_uuid[:2]
        new_prefix = new_uuid[:2]
        
        old_prefix_path = os.path.join(path, old_prefix)
        if os.path.exists(old_prefix_path) and os.path.isdir(old_prefix_path):
            # Procurar arquivos com o UUID antigo na subpasta
            for file in os.listdir(old_prefix_path):
                if old_uuid in file:
                    old_file_path = os.path.join(old_prefix_path, file)
                    new_file = file.replace(old_uuid, new_uuid)
                    
                    # Criar pasta do novo prefixo se não existir
                    new_prefix_path = os.path.join(path, new_prefix)
                    if not os.path.exists(new_prefix_path):
                        os.makedirs(new_prefix_path)
                        print(f"[OK] Criada pasta: {new_prefix_path}")
                    
                    new_file_path = os.path.join(new_prefix_path, new_file)
                    os.rename(old_file_path, new_file_path)
                    print(f"[OK] Movido: {old_prefix}/{file} -> {new_prefix}/{new_file}")
            
            # Remover pasta antiga se ficou vazia
            if os.path.exists(old_prefix_path) and not os.listdir(old_prefix_path):
                os.rmdir(old_prefix_path)
                print(f"[OK] Removida pasta vazia: {old_prefix_path}")

def patch_nbt_files(uuid_dir):
    """Corrige UUID dentro dos arquivos NBT, se necessário."""
    for root, _, files in os.walk(uuid_dir):
        for file in files:
            if file.endswith('.dat'):
                path = os.path.join(root, file)
                try:
                    nbt_file = nbtlib.load(path)
                    if 'UUID' in nbt_file.root:
                        del nbt_file.root['UUID']
                        nbtlib.save(nbt_file)
                        print(f"[OK] Limpou UUID em: {path}")
                except Exception as e:
                    print(f"[ERRO] Não pôde abrir {path}: {e}")

def main():
    if not os.path.exists(PLAYER_LIST):
        print("Arquivo playerlist.txt não encontrado!")
        return

    with open(PLAYER_LIST, 'r') as f:
        players = [line.strip() for line in f if line.strip()]

    for player in players:
        print(f"\n[PROCESSANDO] {player}")
        online_uuid = get_online_uuid(player)
        if not online_uuid:
            print(f"[AVISO] UUID online de {player} não encontrado, pulando...")
            continue

        offline_uuid = get_offline_uuid(player)
        print(f" - UUID Online:  {online_uuid}")
        print(f" - UUID Offline: {offline_uuid}")

        rename_files(online_uuid, offline_uuid)

        # Opcional: Corrigir UUID dentro dos arquivos .dat
        for subdir in SUBDIRS:
            full_path = os.path.join(WORLD_PATH, subdir, offline_uuid)
            if os.path.exists(full_path) and os.path.isdir(full_path):
                patch_nbt_files(full_path)

if __name__ == '__main__':
    main()
