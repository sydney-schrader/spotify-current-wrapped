#!/usr/bin/env python3
from flask import Flask, render_template, request, redirect, url_for, session
import requests
import base64
import json
from datetime import datetime, date
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

class SpotifyAPI:
    def __init__(self, client_id, client_secret):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = "http://127.0.0.1:5000/callback"
    
    def get_authorization_url(self):
        scope = "user-top-read user-read-recently-played"
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": self.redirect_uri,
            "scope": scope,
            "show_dialog": "true"
        }
        from urllib.parse import urlencode
        return f"https://accounts.spotify.com/authorize?{urlencode(params)}"
    
    def get_access_token_from_code(self, code):
        url = "https://accounts.spotify.com/api/token"
        
        headers = {
            "Authorization": f"Basic {base64.b64encode(f'{self.client_id}:{self.client_secret}'.encode()).decode()}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.redirect_uri
        }
        
        response = requests.post(url, headers=headers, data=data)
        if response.status_code == 200:
            return response.json()
        return None
    
    def get_top_artists(self, access_token, time_range="medium_term", limit=5):
        url = f"https://api.spotify.com/v1/me/top/artists"
        headers = {"Authorization": f"Bearer {access_token}"}
        params = {"time_range": time_range, "limit": limit}
        
        response = requests.get(url, headers=headers, params=params)
        if response.status_code == 200:
            return response.json()
        return None
    
    def get_recent_tracks(self, access_token, limit=50):
        """Get recently played tracks (up to 50)"""
        url = "https://api.spotify.com/v1/me/player/recently-played"
        headers = {"Authorization": f"Bearer {access_token}"}
        params = {"limit": limit}
        
        response = requests.get(url, headers=headers, params=params)
        if response.status_code == 200:
            return response.json()
        return None
    
    def estimate_artist_plays(self, access_token, top_artists):
        """Estimate play counts by checking recent tracks"""
        recent = self.get_recent_tracks(access_token)
        artist_plays = {}
        
        if recent and "items" in recent:
            for item in recent["items"]:
                artist_name = item["track"]["artists"][0]["name"]
                artist_plays[artist_name] = artist_plays.get(artist_name, 0) + 1
        
        # Add estimated plays to artist data
        for artist in top_artists.get("items", []):
            artist_name = artist["name"]
            # Estimate based on recent plays or popularity
            estimated_plays = artist_plays.get(artist_name, 0)
            if estimated_plays == 0:
                # Rough estimate based on popularity score
                estimated_plays = max(1, int(artist.get("popularity", 50) / 10))
            
            artist["estimated_plays"] = estimated_plays
        
        return top_artists

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login')
def login():
    client_id = request.form.get('client_id') or session.get('client_id')
    client_secret = request.form.get('client_secret') or session.get('client_secret')
    
    if not client_id or not client_secret:
        return redirect(url_for('index'))
    
    session['client_id'] = client_id
    session['client_secret'] = client_secret
    
    spotify = SpotifyAPI(client_id, client_secret)
    return redirect(spotify.get_authorization_url())

@app.route('/auth', methods=['POST'])
def auth():
    client_id = request.form.get('client_id')
    client_secret = request.form.get('client_secret')
    
    if not client_id or not client_secret:
        return redirect(url_for('index'))
    
    session['client_id'] = client_id
    session['client_secret'] = client_secret
    
    spotify = SpotifyAPI(client_id, client_secret)
    return redirect(spotify.get_authorization_url())

@app.route('/callback')
def callback():
    code = request.args.get('code')
    error = request.args.get('error')
    
    if error:
        return f"Error: {error}"
    
    if not code:
        return "No authorization code received"
    
    client_id = session.get('client_id')
    client_secret = session.get('client_secret')
    
    if not client_id or not client_secret:
        return "Missing client credentials"
    
    spotify = SpotifyAPI(client_id, client_secret)
    token_data = spotify.get_access_token_from_code(code)
    
    if not token_data:
        return "Failed to get access token"
    
    session['access_token'] = token_data['access_token']
    return redirect(url_for('stats'))

@app.route('/stats')
def stats():
    access_token = session.get('access_token')
    if not access_token:
        return redirect(url_for('index'))
    
    client_id = session.get('client_id')
    client_secret = session.get('client_secret')
    spotify = SpotifyAPI(client_id, client_secret)
    
    # Get current year data
    current_year = datetime.now().year
    
    # Get top artists for different time ranges
    time_ranges = {
        "short_term": {"name": "Last 4 weeks", "data": None},
        "medium_term": {"name": "Last 6 months", "data": None},
        "long_term": {"name": f"{current_year} (All time)", "data": None}
    }
    
    for time_range in time_ranges:
        top_artists = spotify.get_top_artists(access_token, time_range, 10)
        if top_artists:
            # Add estimated play counts
            top_artists = spotify.estimate_artist_plays(access_token, top_artists)
            time_ranges[time_range]["data"] = top_artists.get("items", [])[:5]
    
    return render_template('stats.html', time_ranges=time_ranges, current_year=current_year)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)