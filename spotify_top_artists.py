#!/usr/bin/env python3
import requests
import base64
import json
from urllib.parse import urlencode

class SpotifyAPI:
    def __init__(self, client_id, client_secret):
        self.client_id = client_id
        self.client_secret = client_secret
        self.access_token = None
    
    def get_client_credentials_token(self):
        """Get access token using Client Credentials flow (for public data only)"""
        url = "https://accounts.spotify.com/api/token"
        
        headers = {
            "Authorization": f"Basic {base64.b64encode(f'{self.client_id}:{self.client_secret}'.encode()).decode()}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        data = {
            "grant_type": "client_credentials"
        }
        
        response = requests.post(url, headers=headers, data=data)
        if response.status_code == 200:
            self.access_token = response.json()["access_token"]
            return True
        return False
    
    def get_authorization_url(self, redirect_uri, scope):
        """Generate authorization URL for user authentication"""
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "scope": scope,
            "show_dialog": "true"
        }
        return f"https://accounts.spotify.com/authorize?{urlencode(params)}"
    
    def get_access_token_from_code(self, code, redirect_uri):
        """Exchange authorization code for access token"""
        url = "https://accounts.spotify.com/api/token"
        
        headers = {
            "Authorization": f"Basic {base64.b64encode(f'{self.client_id}:{self.client_secret}'.encode()).decode()}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri
        }
        
        response = requests.post(url, headers=headers, data=data)
        if response.status_code == 200:
            token_data = response.json()
            self.access_token = token_data["access_token"]
            return token_data
        return None
    
    def get_top_artists(self, time_range="medium_term", limit=5):
        """Get user's top artists. Requires user authentication."""
        if not self.access_token:
            return None
        
        url = f"https://api.spotify.com/v1/me/top/artists"
        headers = {
            "Authorization": f"Bearer {self.access_token}"
        }
        params = {
            "time_range": time_range,  # short_term, medium_term, long_term
            "limit": limit
        }
        
        response = requests.get(url, headers=headers, params=params)
        if response.status_code == 200:
            return response.json()
        return None

def main():
    print("Spotify Top Artists Fetcher")
    print("=" * 40)
    
    # You need to create a Spotify app at https://developer.spotify.com/dashboard
    client_id = input("Enter your Spotify Client ID: ").strip()
    client_secret = input("Enter your Spotify Client Secret: ").strip()
    
    if not client_id or not client_secret:
        print("Error: Client ID and Client Secret are required!")
        return
    
    spotify = SpotifyAPI(client_id, client_secret)
    
    # For getting personal top artists, we need user authorization
    redirect_uri = "https://example.com/callback"  # Use this in your Spotify app settings
    scope = "user-top-read"
    
    print(f"\n1. Go to this URL to authorize the app:")
    print(spotify.get_authorization_url(redirect_uri, scope))
    print(f"\n2. After clicking 'Agree', you'll be redirected to a broken page")
    print(f"3. Copy the ENTIRE URL from your browser address bar")
    print("4. Look for the 'code=' parameter in that URL")
    
    full_url = input("\nPaste the full redirect URL here: ").strip()
    
    # Extract code from URL
    if "code=" in full_url:
        auth_code = full_url.split("code=")[1].split("&")[0]
        print(f"Extracted code: {auth_code[:20]}...")
    else:
        print("Could not find code in URL. Please enter it manually:")
        auth_code = input("Enter the authorization code: ").strip()
    
    if not auth_code:
        print("Error: Authorization code is required!")
        return
    
    # Exchange code for access token
    token_data = spotify.get_access_token_from_code(auth_code, redirect_uri)
    if not token_data:
        print("Error: Failed to get access token!")
        return
    
    print("\nFetching your top artists...")
    
    # Get top artists for different time ranges
    time_ranges = {
        "short_term": "Last 4 weeks",
        "medium_term": "Last 6 months", 
        "long_term": "All time"
    }
    
    for time_range, description in time_ranges.items():
        print(f"\n{description} Top 5 Artists:")
        print("-" * 30)
        
        top_artists = spotify.get_top_artists(time_range=time_range, limit=5)
        
        if top_artists and "items" in top_artists:
            for i, artist in enumerate(top_artists["items"], 1):
                popularity = artist.get("popularity", "N/A")
                followers = artist.get("followers", {}).get("total", "N/A")
                genres = ", ".join(artist.get("genres", [])[:3])  # Show first 3 genres
                
                print(f"{i}. {artist['name']}")
                print(f"   Popularity: {popularity}/100")
                print(f"   Followers: {followers:,}" if isinstance(followers, int) else f"   Followers: {followers}")
                print(f"   Genres: {genres if genres else 'No genres listed'}")
                print()
        else:
            print("No data available for this time range.")

if __name__ == "__main__":
    main()