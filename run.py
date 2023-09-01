# run.py
from app import create_app
from binarytask import task_bp

app = create_app()

# Register blueprints
app.register_blueprint(task_bp, url_prefix='/task')

if __name__ == '__main__':
    app.run(debug=True)
