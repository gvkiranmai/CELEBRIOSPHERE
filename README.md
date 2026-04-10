Project Setup & Execution
Step 1: Open Project Folder
      Open VS Code
      Click File → Open Folder
      Select the CelebrioSphere folder

Step 2:Open Terminal
       Go to Terminal → New Terminal

Step 3: Install Dependencies
       // Bash
       pip install -r requirements.txt

Step 4:
Run Application
       //Bash
       python app.py

Step 5: Open in Browser
       Open: http://127.0.0.1:5000


Complete Workflow
1. First, set the project directories properly and run the application using python app.py.

2. Open the localhost link in the browser. The Home Page will be displayed first.

3. Click on Login:
    If the user already has an account → Login directly

    If not → Click Sign Up, enter details, and create an account
4. After successful login, the user is redirected to the Upload Page

5. Upload a CSV dataset file

6. Click on Preview to view dataset rows

7. The dataset will then be processed and used for training the model

8. Enter required inputs:
    City
    Event Type
    Budget

9. Select one algorithm:
     Random Forest
     Logistic Regression

10. The system runs the selected algorithm and provides recommended halls

11. The same data is also tested with another algorithm

12. A comparison chart is displayed showing which algorithm performs better
13. If the user is not satisfied with recommendations:
      Go to Halls Page
      Select a city and view all available halls, then if the user likes the halls they can add like.
14. Then all the favorite halls will be visible in Favorite page, then user can select hall.
15.    Finally, the user can Logout safely.
