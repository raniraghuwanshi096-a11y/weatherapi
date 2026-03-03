import requests
import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
from datetime import datetime, timedelta

class handler(BaseHTTPRequestHandler):
    
    def set_headers(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.end_headers()
    
    def do_OPTIONS(self):
        self.set_headers()
        self.wfile.write(b'')
    
    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        params = parse_qs(parsed_path.query)
        
        self.set_headers()
        
        if path == "/" or path == "":
            response = {
                "success": True,
                "api": "🌤️ Zero-Config Weather API",
                "description": "No API keys needed - Just copy, deploy, use!",
                "endpoints": {
                    "current_weather": "/weather?city=mumbai",
                    "forecast": "/forecast?city=mumbai&days=3",
                    "multiple_cities": "/multiple?cities=mumbai,delhi,bangalore",
                    "air_quality": "/air?city=mumbai",
                    "marine": "/marine?city=mumbai"
                },
                "data_sources": [
                    "wttr.in (free)",
                    "Open-Meteo (free)", 
                    "7Timer! (free)",
                    "Weather.gov (free)"
                ]
            }
            
        elif path == "/weather":
            city = params.get('city', ['mumbai'])[0]
            
            # Try multiple free sources
            try:
                # Source 1: wttr.in
                url = f"https://wttr.in/{city}?format=j1"
                resp = requests.get(url, timeout=5)
                data = resp.json()
                
                response = {
                    "success": True,
                    "source": "wttr.in (free)",
                    "location": city,
                    "timestamp": datetime.now().isoformat(),
                    "weather": {
                        "temperature": data['current_condition'][0]['temp_C'],
                        "feels_like": data['current_condition'][0]['FeelsLikeC'],
                        "humidity": data['current_condition'][0]['humidity'],
                        "wind_speed": data['current_condition'][0]['windspeedKmph'],
                        "wind_direction": data['current_condition'][0]['winddir16Point'],
                        "pressure": data['current_condition'][0]['pressure'],
                        "precipitation": data['current_condition'][0]['precipMM'],
                        "clouds": data['current_condition'][0]['cloudcover'],
                        "visibility": data['current_condition'][0]['visibility'],
                        "uv_index": data['current_condition'][0]['uvIndex'],
                        "condition": data['current_condition'][0]['weatherDesc'][0]['value']
                    }
                }
            except:
                # Source 2: Open-Meteo (fallback)
                try:
                    geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1"
                    geo_resp = requests.get(geo_url)
                    geo_data = geo_resp.json()
                    
                    if geo_data.get('results'):
                        lat = geo_data['results'][0]['latitude']
                        lon = geo_data['results'][0]['longitude']
                        
                        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
                        weather_resp = requests.get(weather_url)
                        weather_data = weather_resp.json()
                        
                        response = {
                            "success": True,
                            "source": "Open-Meteo (free)",
                            "location": city,
                            "timestamp": datetime.now().isoformat(),
                            "weather": weather_data.get('current_weather', {})
                        }
                    else:
                        response = {"success": False, "error": "City not found"}
                except:
                    response = {"success": False, "error": "All sources failed"}
        
        elif path == "/forecast":
            city = params.get('city', ['mumbai'])[0]
            days = int(params.get('days', ['3'])[0])
            
            # Get coordinates first
            geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1"
            geo_resp = requests.get(geo_url)
            geo_data = geo_resp.json()
            
            if geo_data.get('results'):
                lat = geo_data['results'][0]['latitude']
                lon = geo_data['results'][0]['longitude']
                
                # Get forecast from Open-Meteo
                forecast_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=temperature_2m,relativehumidity_2m,windspeed_10m,precipitation&forecast_days={days}"
                forecast_resp = requests.get(forecast_url)
                forecast_data = forecast_resp.json()
                
                response = {
                    "success": True,
                    "source": "Open-Meteo (free)",
                    "location": city,
                    "forecast_days": days,
                    "data": forecast_data
                }
            else:
                response = {"success": False, "error": "City not found"}
        
        elif path == "/multiple":
            cities = params.get('cities', ['mumbai,delhi'])[0].split(',')
            
            results = []
            for city in cities[:3]:  # Limit to 3 cities
                try:
                    url = f"https://wttr.in/{city.strip()}?format=j1"
                    resp = requests.get(url, timeout=3)
                    data = resp.json()
                    
                    results.append({
                        "city": city.strip(),
                        "temperature": data['current_condition'][0]['temp_C'],
                        "condition": data['current_condition'][0]['weatherDesc'][0]['value'],
                        "humidity": data['current_condition'][0]['humidity']
                    })
                except:
                    results.append({
                        "city": city.strip(),
                        "error": "Failed to fetch"
                    })
            
            response = {
                "success": True,
                "source": "Multiple free APIs",
                "results": results
            }
        
        elif path == "/air":
            city = params.get('city', ['mumbai'])[0]
            
            # Air quality from Open-Meteo (free)
            geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1"
            geo_resp = requests.get(geo_url)
            geo_data = geo_resp.json()
            
            if geo_data.get('results'):
                lat = geo_data['results'][0]['latitude']
                lon = geo_data['results'][0]['longitude']
                
                air_url = f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lat}&longitude={lon}&current=european_aqi,pm10,pm2_5,nitrogen_dioxide,ozone,sulphur_dioxide"
                air_resp = requests.get(air_url)
                air_data = air_resp.json()
                
                response = {
                    "success": True,
                    "source": "Open-Meteo Air Quality (free)",
                    "location": city,
                    "air_quality": air_data.get('current', {})
                }
            else:
                response = {"success": False, "error": "City not found"}
        
        elif path == "/marine":
            city = params.get('city', ['mumbai'])[0]
            
            # Marine weather from 7Timer! (free)
            # Using approximate coordinates for coastal cities
            coords = {
                'mumbai': (19.0760, 72.8777),
                'chennai': (13.0827, 80.2707),
                'kolkata': (22.5726, 88.3639),
                'goa': (15.2993, 74.1240)
            }
            
            lat, lon = coords.get(city.lower(), (19.0760, 72.8777))
            
            marine_url = f"http://www.7timer.info/bin/api.pl?lon={lon}&lat={lat}&product=marine&output=json"
            marine_resp = requests.get(marine_url)
            marine_data = marine_resp.json()
            
            response = {
                "success": True,
                "source": "7Timer! Marine (free)",
                "location": city,
                "marine_data": marine_data
            }
        
        else:
            response = {"success": False, "error": "Invalid endpoint"}
        
        self.wfile.write(json.dumps(response, indent=2).encode())