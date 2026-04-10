from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import pandas as pd
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

app = Flask(__name__)
app.secret_key = "secretkey123"


# ---------------- HOME ----------------
@app.route('/')
def home():
    return render_template("home.html")


# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET','POST'])
def login():
    logout_msg = request.args.get('logout_msg')
    error = None
    success = False   

    if request.method == 'POST':

        email = request.form['email'].strip().lower()
        password = request.form['password'].strip()

        file_path = "dataset/users.csv"
        if not os.path.exists(file_path):
            return render_template("login.html", error="No users found. Please sign up first.", success=False)

        df = pd.read_csv(file_path)

        df.columns = df.columns.str.strip().str.lower()
        df['email'] = df['email'].astype(str).str.strip().str.lower()
        df['password'] = df['password'].astype(str).str.strip()

        print("INPUT:", email, password)

        user = df[(df['email'] == email) & (df['password'] == password)]

        print("MATCH:", user)

        if not user.empty:
            session['email'] = email
            session['name'] = str(user.iloc[0]['name']).title()
            success = True   # ✅ TRIGGER POPUP (NO REDIRECT HERE)
        else:
            error = "Invalid Email or Password"

    return render_template("login.html", error=error, success=success, logout_msg=logout_msg, name=session.get('name', 'User'))


# ---------------- SIGNUP ----------------
@app.route('/signup', methods=['GET','POST'])
def signup():

    message = None
    error = None

    if request.method == 'POST':

        name = request.form['name']
        dob = request.form['dob']
        email = request.form['email']
        password = request.form['password']

        file_path = "dataset/users.csv"

        if not os.path.exists(file_path):
            df = pd.DataFrame(columns=['name','dob','email','password'])
            df.to_csv(file_path, index=False)

        df = pd.read_csv(file_path)

        if email in df['email'].values:
            error = "User already exists"
        else:
            new_user = pd.DataFrame([[name, dob, email, password]],
                                    columns=['name','dob','email','password'])

            df = pd.concat([df, new_user], ignore_index=True)
            df.to_csv(file_path, index=False)

            message = "Account created successfully!"

    return render_template("signup.html", message=message, error=error)


# ---------------- FORGOT PASSWORD ----------------
@app.route('/forgot', methods=['GET','POST'])
def forgot():

    password = None
    error = None

    if request.method == 'POST':

        email = request.form['email']

        df = pd.read_csv("dataset/users.csv")

        user = df[df['email'] == email]

        if not user.empty:
            password = user.iloc[0]['password']
        else:
            error = "Email not found"

    return render_template("forgot.html", password=password, error=error)

# ---------------- HOME PAGE ----------------
@app.route('/home')
def home_page():

    if 'email' not in session:
        return redirect(url_for('login'))

    show_popup = session.pop('show_popup', False)

    return render_template("home.html", show_popup=show_popup)


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    name = session.get('name', 'User')
    session.pop('email', None)
    session.pop('name', None)
    return redirect(url_for('login', logout_msg=f"{name} has successfully logged out."))


# ---------------- UPLOAD CSV ----------------
@app.route('/upload', methods=['GET','POST'])
def upload():

    if request.method == 'POST':

        file = request.files['file']

        if file:
            content = file.read()
            total = len(content.splitlines()) - 1
            file.seek(0)
            
            df = pd.read_csv(file)

            table = df.head().to_html(classes="table table-bordered")

            session['table'] = table
            session['uploaded_csv'] = df.to_json()

            return render_template("preview.html", table=table, total=total)

    return render_template("upload.html")


# ---------------- TRAIN ----------------

@app.route('/preview')
def preview():

    df = pd.read_csv("dataset/halls.csv")

    with open("dataset/halls.csv", "rb") as f:
        total = len(f.read().splitlines()) - 1

    table = df.head().to_html(classes='table table-bordered')

    return render_template("preview.html", table=table, total=total)


# ---------------- HALLS PAGE ----------------
@app.route('/halls')
def halls_page():
    return render_template("halls.html")


# ---------------- 🔥 AJAX API ----------------
@app.route('/get_halls/<city>')
def get_halls(city):

    df = pd.read_csv("dataset/halls.csv")

    # ✅ CLEAN DATA
    df['city'] = df['city'].astype(str).str.strip().str.lower()
    city = city.strip().lower()

    # ✅ FILTER CITY
    df = df[df['city'] == city]

    # ✅ COMBINE EVENTS & BUDGETS
    def group_events(group):
        d = group.iloc[0].to_dict()
        d['budgets'] = dict(zip(group['event'].str.title(), group['budget']))
        return pd.Series(d)

    if not df.empty:
        df = df.groupby('hall_name', group_keys=False).apply(group_events).reset_index(drop=True)

    # ✅ RESET INDEX (IMPORTANT)
    df = df.reset_index(drop=True)

    # ✅ ADD FAVORITES FLAG
    df['is_favorite'] = False
    if 'email' in session:
        fav_file = "dataset/favorites.csv"
        if os.path.exists(fav_file):
            df_fav = pd.read_csv(fav_file)
            user_favs = df_fav[df_fav['email'] == session['email']]['hall_name'].tolist()
            df['is_favorite'] = df['hall_name'].isin(user_favs)

    # ✅ SORT (OPTIONAL → BEST LOOK)
    if 'rating' in df.columns:
        df = df.sort_values(by='rating', ascending=False)

    return df.to_json(orient='records')



# ---------------- RECOMMENDATION ----------------
@app.route('/recommendation', methods=['GET','POST'])
def recommendation():

    halls = []
    message = None
    model = None
    event = None

    page = int(request.args.get('page', 1))
    per_page = 3

    if request.method == 'POST':

        city = request.form['city'].lower()
        event = request.form['event'].lower()
        model = request.form['model']

        try:
            budget = int(request.form['budget'])
            ac = int(request.form.get('ac', 0))
            parking = int(request.form.get('parking', 0))
        except:
            message = "Please enter valid numeric inputs."
            return render_template("recommendation.html", halls=halls, message=message)

        df = pd.read_csv("dataset/halls.csv")

        # Cleaning
        df['city'] = df['city'].str.lower()
        df['event'] = df['event'].str.lower()
        df['budget'] = pd.to_numeric(df['budget'], errors='coerce')
        df['rating'] = pd.to_numeric(df['rating'], errors='coerce')
        df['ac'] = pd.to_numeric(df['ac'], errors='coerce')
        df['parking'] = pd.to_numeric(df['parking'], errors='coerce')

        # Filter halls (base: city, event, and budget <= input)
        filtered = df[
            (df['city'] == city) &
            (df['event'] == event) &
            (df['budget'] <= budget)
        ].copy()

        # For RandomForest, treat AC and parking as preferences if checked
        if model.lower() == "randomforest":
            if ac == 1:
                filtered = filtered[filtered['ac'] == 1]
            if parking == 1:
                filtered = filtered[filtered['parking'] == 1]

        # Nearest budget fallback if no matches found within budget
        if filtered.empty:
            temp = df[
                (df['city'] == city) &
                (df['event'] == event)
            ].copy()
            if temp.empty:
                message = f"No halls found in {city.title()} for {event.title()}."
                return render_template("recommendation.html", halls=[], message=message)
            
            if model.lower() == "randomforest":
                if ac == 1 and not temp[temp['ac'] == 1].empty:
                    temp = temp[temp['ac'] == 1]
                if parking == 1 and not temp[temp['parking'] == 1].empty:
                    temp = temp[temp['parking'] == 1]
            
            temp['diff'] = (temp['budget'] - budget).abs()
            temp = temp.sort_values(by='diff')
            filtered = temp.copy()
            message = f"No halls found under ₹{budget}. Showing nearest halls."

        # Target variable
        y = (filtered['rating'] > 4).astype(int)

        # Initialize all_metrics if not exists
        if 'all_metrics' not in session:
            session['all_metrics'] = {}

        # Logistic Regression
        if 'logisticregression' not in session['all_metrics']:
            X_lr = filtered[['budget']]
            clf_lr = LogisticRegression(max_iter=1000)
            if y.nunique() < 2:
                metrics_lr = {
                    "accuracy": 100.0,
                    "precision": 100.0 if y.iloc[0]==1 else 0.0,
                    "recall": 100.0 if y.iloc[0]==1 else 0.0,
                    "f1": 100.0 if y.iloc[0]==1 else 0.0,
                    "cm": [[0,0],[0,0]]
                }
                filtered['score_lr'] = 0
            else:
                clf_lr.fit(X_lr, y)
                y_pred_lr = clf_lr.predict(X_lr)
                probs_lr = clf_lr.predict_proba(X_lr)
                filtered['score_lr'] = probs_lr[:,1] if probs_lr.shape[1] > 1 else probs_lr[:,0]
                metrics_lr = {
                    "accuracy": round(accuracy_score(y, y_pred_lr)*100,2),
                    "precision": round(precision_score(y, y_pred_lr, zero_division=0)*100,2),
                    "recall": round(recall_score(y, y_pred_lr, zero_division=0)*100,2),
                    "f1": round(f1_score(y, y_pred_lr, zero_division=0)*100,2),
                    "cm": confusion_matrix(y, y_pred_lr).tolist()
                }
            session['all_metrics']['LogisticRegression'] = metrics_lr

        # Random Forest
        X_rf = filtered[['rating','ac','parking','budget']]
        clf_rf = RandomForestClassifier(n_estimators=100, random_state=42)
        model_key = "RandomForest"

        if y.nunique() < 2:
            filtered['score_rf'] = 0
            y_pred_rf = y
            metrics_rf = {
                "accuracy": 100.0,
                "precision": 100.0 if y.iloc[0]==1 else 0.0,
                "recall": 100.0 if y.iloc[0]==1 else 0.0,
                "f1": 100.0 if y.iloc[0]==1 else 0.0,
                "cm": [[0,0],[0,0]]
            }
        else:
            clf_rf.fit(X_rf, y)
            y_pred_rf = clf_rf.predict(X_rf)
            probs_rf = clf_rf.predict_proba(X_rf)
            filtered['score_rf'] = probs_rf[:,1] if probs_rf.shape[1] > 1 else probs_rf[:,0]
            metrics_rf = {
                "accuracy": round(accuracy_score(y, y_pred_rf)*100,2),
                "precision": round(precision_score(y, y_pred_rf, zero_division=0)*100,2),
                "recall": round(recall_score(y, y_pred_rf, zero_division=0)*100,2),
                "f1": round(f1_score(y, y_pred_rf, zero_division=0)*100,2),
                "cm": confusion_matrix(y, y_pred_rf).tolist()
            }

        # Store metrics in session
        session['all_metrics'][model_key] = metrics_rf
        session.modified = True

        session['filtered_data'] = filtered.to_dict()
        session['model'] = model.lower()
        page = 1

    # Pagination
    if 'filtered_data' in session:
        filtered = pd.DataFrame(session['filtered_data'])
        start = (page - 1) * per_page
        end = start + per_page
        halls = filtered.iloc[start:end].to_dict(orient='records')
        has_next = end < len(filtered)
    else:
        has_next = False

    return render_template(
        "recommendation.html",
        halls=halls,
        message=message,
        model=session.get('model', ''),
        event=event,
        page=page,
        has_next=has_next
    )

# ---------------- TOGGLE FAVORITE ----------------
@app.route('/toggle_favorite', methods=['POST'])
def toggle_favorite():
    if 'email' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'})
        
    data = request.get_json()
    hall_name = data.get('hall_name')
    email = session['email']
    
    if not hall_name:
        return jsonify({'status': 'error', 'message': 'No hall name provided'})
        
    fav_file = "dataset/favorites.csv"
    if not os.path.exists(fav_file):
        pd.DataFrame(columns=['email', 'hall_name']).to_csv(fav_file, index=False)
        
    df_fav = pd.read_csv(fav_file)
    
    # Check if already favored
    match = df_fav[(df_fav['email'] == email) & (df_fav['hall_name'] == hall_name)]
    if not match.empty:
        # Remove
        df_fav = df_fav[~((df_fav['email'] == email) & (df_fav['hall_name'] == hall_name))]
        status = 'removed'
    else:
        # Add
        new_fav = pd.DataFrame([{'email': email, 'hall_name': hall_name}])
        df_fav = pd.concat([df_fav, new_fav], ignore_index=True)
        status = 'added'
        
    df_fav.to_csv(fav_file, index=False)
    return jsonify({'status': status})

# ---------------- FAVORITES PAGE ----------------
@app.route('/favorites')
def favorites():
    if 'email' not in session:
        return redirect(url_for('login'))
        
    fav_file = "dataset/favorites.csv"
    halls_file = "dataset/halls.csv"
    fav_halls = []
    
    if os.path.exists(fav_file) and os.path.exists(halls_file):
        df_fav = pd.read_csv(fav_file)
        user_favs = df_fav[df_fav['email'] == session['email']]['hall_name'].tolist()
        
        if user_favs:
            df_halls = pd.read_csv(halls_file)
            user_halls_df = df_halls[df_halls['hall_name'].isin(user_favs)]
            
            # Combine budgets
            def group_events(group):
                d = group.iloc[0].to_dict()
                d['budgets'] = dict(zip(group['event'].str.title(), group['budget']))
                return pd.Series(d)
                
            if not user_halls_df.empty:
                user_halls_df = user_halls_df.groupby('hall_name', group_keys=False).apply(group_events).reset_index(drop=True)
                fav_halls = user_halls_df.to_dict(orient='records')
            
    return render_template("favorites.html", halls=fav_halls)

# ---------------- CHART ----------------
@app.route('/chart')
def chart():
    all_metrics = session.get('all_metrics', {})
    print("DEBUG:", all_metrics)  # 👉 check console
    return render_template("chart.html", all_metrics=all_metrics)


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)