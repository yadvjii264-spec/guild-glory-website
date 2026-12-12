import os
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from pymongo import MongoClient, DESCENDING
from werkzeug.security import check_password_hash, generate_password_hash
from bson import ObjectId

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-before-deploying")
MONGO_URI = os.environ.get("MONGO_URI", "")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "@ONLY_YADAV")
# Set ADMIN_PASSWORD_HASH in hosting. Generate with:
# python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('YOUR_STRONG_PASSWORD'))"
ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH", "")
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000) if MONGO_URI else None
db = client[os.environ.get("MONGO_DB", "guild_glory")] if client is not None else None

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin"): return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def collections_ready():
    if db is None: return False
    try:
        client.admin.command("ping")
        return True
    except Exception:
        return False

@app.route("/")
def home():
    return redirect(url_for("dashboard") if session.get("admin") else url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username=request.form.get("username","").strip()
        password=request.form.get("password","")
        if not ADMIN_PASSWORD_HASH:
            flash("Admin password hash is not configured. Set ADMIN_PASSWORD_HASH in hosting.", "error")
        elif username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session.clear(); session["admin"]=True; session["username"]=username
            return redirect(url_for("dashboard"))
        else: flash("Invalid owner credentials.", "error")
    return render_template("login.html")

@app.post("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    ready=collections_ready()
    stats={"players":0,"glory":0,"guilds":0}
    top=[]
    if ready:
        stats["players"]=db.players.count_documents({})
        stats["guilds"]=db.guilds.count_documents({})
        agg=list(db.players.aggregate([{"$group":{"_id":None,"total":{"$sum":"$glory"}}}]))
        stats["glory"]=agg[0]["total"] if agg else 0
        top=list(db.players.find().sort("glory",DESCENDING).limit(8))
    return render_template("dashboard.html", stats=stats, top=top, db_ready=ready)

@app.route("/players", methods=["GET","POST"])
@login_required
def players():
    if not collections_ready(): flash("MongoDB is not connected. Configure MONGO_URI.", "error"); return render_template("players.html", players=[])
    if request.method=="POST":
        name=request.form.get("name","").strip()
        uid=request.form.get("uid","").strip()
        guild=request.form.get("guild","").strip()
        if not name or not uid: flash("Player name and UID are required.", "error")
        elif db.players.find_one({"uid":uid}): flash("That UID already exists.", "error")
        else:
            db.players.insert_one({"name":name,"uid":uid,"guild":guild,"glory":0,"created_at":datetime.now(timezone.utc)})
            flash("Player added.", "success")
        return redirect(url_for("players"))
    data=list(db.players.find().sort("created_at",DESCENDING))
    return render_template("players.html", players=data)

@app.post("/players/<pid>/glory")
@login_required
def update_glory(pid):
    if not collections_ready(): flash("MongoDB is not connected.", "error"); return redirect(url_for("players"))
    try: amount=int(request.form.get("amount","0"))
    except ValueError: amount=0
    action=request.form.get("action")
    if amount<=0 or amount>1000000 or action not in ("add","remove"):
        flash("Enter a valid positive Glory amount.", "error")
    else:
        player=db.players.find_one({"_id":ObjectId(pid)})
        if not player: flash("Player not found.", "error")
        elif action=="remove" and player.get("glory",0)<amount: flash("Not enough Glory to remove.", "error")
        else:
            delta=amount if action=="add" else -amount
            db.players.update_one({"_id":ObjectId(pid)},{"$inc":{"glory":delta}})
            db.glory_logs.insert_one({"player_uid":player["uid"],"player_name":player["name"],"delta":delta,"created_at":datetime.now(timezone.utc)})
            flash("Glory updated.", "success")
    return redirect(url_for("players"))

@app.post("/players/<pid>/delete")
@login_required
def delete_player(pid):
    if collections_ready(): db.players.delete_one({"_id":ObjectId(pid)})
    flash("Player deleted.", "success")
    return redirect(url_for("players"))

@app.route("/guilds", methods=["GET","POST"])
@login_required
def guilds():
    if not collections_ready(): flash("MongoDB is not connected. Configure MONGO_URI.", "error"); return render_template("guilds.html", guilds=[])
    if request.method=="POST":
        name=request.form.get("name","").strip()
        tag=request.form.get("tag","").strip()
        if name: db.guilds.update_one({"name":name},{"$set":{"name":name,"tag":tag}},upsert=True); flash("Guild saved.", "success")
        return redirect(url_for("guilds"))
    return render_template("guilds.html", guilds=list(db.guilds.find().sort("name",1)))

@app.route("/leaderboard")
@login_required
def leaderboard():
    rows=list(db.players.find().sort("glory",DESCENDING).limit(100)) if collections_ready() else []
    return render_template("leaderboard.html", rows=rows)

@app.route("/settings", methods=["GET","POST"])
@login_required
def settings():
    if request.method=="POST" and collections_ready():
        db.settings.update_one({"_id":"main"},{"$set":{"bot_name":request.form.get("bot_name","").strip(),"guild_name":request.form.get("guild_name","").strip()}},upsert=True)
        flash("Settings saved.", "success")
    config=db.settings.find_one({"_id":"main"}) if collections_ready() else {}
    return render_template("settings.html", config=config or {})

@app.get("/health")
def health():
    return jsonify({"ok":collections_ready(),"service":"guild-glory-admin"})

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT","5000")),debug=False)
