FREE FIRE GUILD GLORY - WEBSITE BACKEND

1) Python 3.10+ install karein.
2) pip install -r requirements.txt
3) MongoDB Atlas me free cluster/database banayein, Network Access me hosting IP allow karein (production me 0.0.0.0/0 sirf zarurat par).
4) Environment variables set karein:
   MONGO_URI = Atlas connection string
   MONGO_DB = guild_glory (optional)
   ADMIN_USERNAME = @ONLY_YADAV
   ADMIN_PASSWORD_HASH = strong password ka hash
   SECRET_KEY = long random secret
5) Hash generate:
   python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('YOUR_STRONG_PASSWORD'))"
   Apna naya strong password use karein. Chat me diya password production me use na karein.
6) Local run: python app.py
7) Render: repo GitHub par push karein, Render par New Web Service > connect repo.
   Build: pip install -r requirements.txt
   Start: gunicorn app:app
   Env vars add karein. render.yaml bhi diya hai.

Routes: /login, /dashboard, /players, /guilds, /leaderboard, /settings, /health
IMPORTANT: Ye admin panel manually Glory records manage karta hai; Garena ke official game servers se data fetch/modify nahi karta.
