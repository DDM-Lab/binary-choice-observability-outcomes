from flask_wtf import FlaskForm
from wtforms import SubmitField

class ButtonFormTask(FlaskForm):
    button1 = SubmitField('Button 1')
    button2 = SubmitField('Button 2')
    
class ButtonFormHome(FlaskForm):
    start_task = SubmitField('Start Task')  # Custom submit button for starting the task