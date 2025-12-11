import pandas as pd
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
from datetime import datetime
import io
import requests
import math
import time

# CONFIGURAÇÕES DA NASA
MAP_KEY = "726197e101f0722ba6a0f1a054c6a5ad"
SOURCE = "VIIRS_SNPP_NRT" 

# ---------------------------------------------------------
# CÁLCULO DE DIREÇÃO
# ---------------------------------------------------------
def get_direction(lat1, lon1, lat2, lon2):
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    diff_lon = math.radians(lon2 - lon1)

    x = math.sin(diff_lon) * math.cos(lat2_rad)
    y = math.cos(lat1_rad) * math.sin(lat2_rad) - (math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(diff_lon))

    initial_bearing = math.atan2(x, y)
    initial_bearing = math.degrees(initial_bearing)
    compass_bearing = (initial_bearing + 360) % 360

    dirs = ["Norte", "Nordeste", "Leste", "Sudeste", "Sul", "Sudoeste", "Oeste", "Noroeste"]
    index = round(compass_bearing / 45) % 8
    return dirs[index]

# ---------------------------------------------------------
# FUNÇÃO AUXILIAR: DESCOBRIR NOME DA CIDADE
# ---------------------------------------------------------
def get_location_name(geolocator, lat, lon):
    try:
        # Timeout curto para não travar se demorar
        location = geolocator.reverse((lat, lon), exactly_one=True, language='pt', timeout=2)
        if location:
            addr = location.raw.get('address', {})
            # Prioridade: Cidade -> Vila -> Condado -> Estrada
            return addr.get('city') or addr.get('town') or addr.get('village') or addr.get('hamlet') or addr.get('county') or "Área Remota"
    except:
        return "Local Desconhecido"
    return "Local Desconhecido"

# ---------------------------------------------------------
# FUNÇÃO PRINCIPAL
# ---------------------------------------------------------
def run_browser_use_task(location: str) -> str:
    try:
        print(f"\n>>> 🌍 INICIANDO RASTREADOR: {location}")
        
        geolocator = Nominatim(user_agent="nasa_fire_tracker_v5")
        loc_data = geolocator.geocode(location)
        
        if not loc_data:
            return "UNKNOWN|Cidade não encontrada."
            
        user_coords = (loc_data.latitude, loc_data.longitude)
        
        # Baixar dados
        today_str = datetime.now().strftime("%Y-%m-%d")
        api_url = f"https://firms.modaps.eosdis.nasa.gov/usfs/api/area/csv/{MAP_KEY}/{SOURCE}/world/1"
        response = requests.get(api_url)
        
        if response.status_code != 200: return f"ERROR|Erro NASA: {response.status_code}"

        # Filtragem
        df = pd.read_csv(io.StringIO(response.text))
        lat, lon = user_coords
        
        # Filtro inicial de área
        nearby_df = df[
            (df['latitude'] >= lat - 1) & (df['latitude'] <= lat + 1) &
            (df['longitude'] >= lon - 1) & (df['longitude'] <= lon + 1)
        ]

        fires_nearby = []
        for index, row in nearby_df.iterrows():
            fire_coords = (row['latitude'], row['longitude'])
            dist_km = geodesic(user_coords, fire_coords).km
            
            if dist_km <= 50:
                direcao = get_direction(lat, lon, row['latitude'], row['longitude'])
                fires_nearby.append({
                    "dist": round(dist_km, 1),
                    "dir": direcao,
                    "lat": row['latitude'],
                    "lon": row['longitude']
                })

        fires_nearby.sort(key=lambda x: x['dist'])
        count = len(fires_nearby)
        
        if count == 0:
            return f"FIRE_SAFE|Nenhum foco num raio de 50km."
        
        # --- AQUI ESTÁ A MUDANÇA PARA LISTA DETALHADA ---
        # Pegamos os top 5 e buscamos o nome para CADA UM
        formatted_list = []
        
        print("🗺️ Detalhando locais próximos...")
        
        # Pega até 5 focos para não demorar muito na geocodificação
        top_fires = fires_nearby[:5]
        
        for fire in top_fires:
            city_name = get_location_name(geolocator, fire['lat'], fire['lon'])
            # Formato: "42.2km ao Norte (Perto de Midlothian)"
            item = f"{fire['dist']}km ao {fire['dir']} (Perto de {city_name})"
            formatted_list.append(item)
            # Pequena pausa para não bloquear a API de mapas
            time.sleep(0.5)

        # Usamos "||" como separador para o app.py saber que é uma lista
        detalhes_str = "||".join(formatted_list)
        
        if count > 20:
            return f"FIRE_RISK_EXTREME|{detalhes_str}"
        else:
            return f"FIRE_RISK_HIGH|{detalhes_str}"

    except Exception as e:
        print(f"❌ ERRO: {e}")
        return f"ERROR|{str(e)}"