import os

from flask import Flask, jsonify, render_template, request
from flask_wtf import FlaskForm
from wtforms import SubmitField, StringField

# Typically in a production setting, this file would be divided up into multiple files
# I kept it as one file to demonstrate how different things work together for simplicity


app = Flask(__name__)
# SECRET_KEY is required for generation of wtforms CSRF tokens
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or "your secret key"


class ButtonFormTask(FlaskForm):
    """ button1 = SubmitField('Button 1', render_kw={"onclick": "your_submit_function()"})
    button2 = SubmitField('Button 2', render_kw={"onclick": "your_submit_function()"}) """
    button1 = SubmitField('A')
    button2 = SubmitField('B')
    dynamic_text_Feedback = StringField('Dynamic Text Feedback', default='testing 123')  # StringField to hold dynamic text
    dynamic_text_Cue = StringField('test')  # StringField to hold dynamic text
    question = StringField('question')  # StringField to hold question text

    clicked_button = StringField('Clicked Button')  # Add this field

counter = 0

@app.route("/", methods=["GET", "POST"])
def index():
    global counter

    form = ButtonFormTask()
    #counter = 0
    if request.method == "POST":
        counter +=1
        if form.validate_on_submit():
           
           print(f"form.button1.data = {form.button1.data}")
           print(f"form.button2.data = {form.button2.data}")
           print(f"form.clicked_button.data = {form.clicked_button.data}")
           

           form.dynamic_text_Feedback.data = f"Your choice was: {counter}"
           #print("you typed:", form.dynamic_text_Feedback.data)
           #return jsonify(data={"you typed": form.dynamic_text_Feedback.data})
        else:
            return jsonify(data=form.errors)
        
    #form.dynamic_text_Feedback.data = "Feedback: Your choice was:" 

    return render_template("test.html", form=form)


app.run(host="127.0.0.1", port=5000)