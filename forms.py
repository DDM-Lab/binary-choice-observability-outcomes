from flask_wtf import FlaskForm
from wtforms import SubmitField, StringField, SelectField

class ButtonFormTask(FlaskForm):
    button1 = SubmitField('Button 1')
    button2 = SubmitField('Button 2')
    dynamic_text_Feedback = StringField('')  # StringField to hold dynamic text
    dynamic_text_Cue = StringField('')  # StringField to hold dynamic text
    question = StringField('')  # StringField to hold question text
    clicked_button = StringField('')
    
class ButtonFormHome(FlaskForm):
    start_task = SubmitField('Start Task')  # Custom submit button for starting the task

class DropdownForm(FlaskForm):
    choice = SelectField('Choose a Condition to test', choices=[])
    start_task = SubmitField('Begin')  # Custom submit button for starting the task