from flask_wtf import FlaskForm
from wtforms import SubmitField, StringField

class ButtonFormTask(FlaskForm):
    button1 = SubmitField('Button 1')
    button2 = SubmitField('Button 2')
    dynamic_text_Feedback = StringField('')  # StringField to hold dynamic text
    dynamic_text_Cue = StringField('')  # StringField to hold dynamic text
    question = StringField('')  # StringField to hold question text
    
class ButtonFormHome(FlaskForm):
    start_task = SubmitField('Start Task')  # Custom submit button for starting the task