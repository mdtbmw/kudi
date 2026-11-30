# Kudi

Video Demo URL: https://www.youtube.com/watch?v=v64yD-Xkq_w

## What it is

Kudi is a simple personal money tracker I built as my final project for CS50x. I wanted a plain tool that shows me where my money goes each month, in Naira, without adverts or clutter. I open it, I add what I earned and what I spent, and I can see at a glance whether I am on track. I built it with Flask, Python, SQLite, JavaScript, HTML and CSS, and I used an AI helper to help me write and check parts of this app.

## What it does

You create an account with a username and a password, and you log in to see your own money only. Passwords are stored as hashes, never as plain text. You can add income and expenses with a category, a date and a short note, and you can edit or delete any entry later if you made a mistake. The dashboard shows your balance, what you earned this month and what you spent this month, plus a simple bar chart of income and spending over the last six months. You can set a monthly budget for a category such as Food or Transport, and the app warns you when your spending passes that budget. You can set a savings goal and add money to it over time. You can search your transactions by word and filter them by type, category and month, and you can download them all as a CSV file.

## How to run it

You need Python 3 on your computer. Go into the project folder, install the packages with pip install -r requirements.txt, and start the app with flask run. Open the address Flask prints in your browser, usually http://127.0.0.1:5000, and register an account. The app creates the database file kudi.db the first time it runs.

## What each file does

app.py holds the whole web app. It sets up Flask and the database, creates the tables if they are missing, and defines every page and action. helpers.py holds the small shared pieces: the apology page, the login check, and the filter that formats money in Naira. requirements.txt lists the packages the app needs, which are cs50, Flask and Flask-Session. kudi.db is the SQLite database where accounts, transactions, budgets and goals are stored. static/styles.css holds the whole look of the site in one place. templates/layout.html is the shared page frame with the navigation bar and the footer. templates/index.html is the dashboard. templates/transactions.html is the searchable and filterable list of all transactions. templates/add.html and templates/edit.html are the forms for adding and changing a transaction. templates/budgets.html and templates/goals.html hold the budgets and the goals. templates/login.html and templates/register.html are the sign in and sign up forms, and templates/apology.html is the simple error page.

## Design choices

I kept the design clean and minimal on purpose. The background is white, the text is near black, and yellow is the only accent colour, used for buttons, the logo mark, the income bars in the chart and the budget warning. I used no gradients, no glows, no glass panels and no decorative shapes, because I wanted the numbers to be the thing you notice. I used plain human words in the interface, such as Add, Save, Delete and Over budget. The layout is a single narrow column that works on a phone as well as on a laptop, and every page shares the same navigation so you can always get back to the dashboard. All money is in Naira throughout, because that is the money I use every day, and the chart is drawn with plain JavaScript and CSS, with no chart library, so the whole app stays small and easy to read.

## What I learned and what I would add next

This project pulled together almost everything from the course for me: forms and routes from the Flask weeks, SQL queries with grouping and filtering, password hashing, sessions, and JavaScript that changes the page without reloading it. The hardest part was keeping the money maths right on the dashboard, in the budgets and in the goals, so I tested each one by hand with real numbers. If I keep working on Kudi, I would add recurring transactions, a monthly report by category, and a way to change your password in the app. For now it does the job I built it for: it tells me, in plain numbers, how my money is doing.
