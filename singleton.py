class GlobalState:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.values = {
                "agent": None,
                "ibldata": None
            }  # Use a dictionary to store multiple variables
        return cls._instance

    def update_value(self, variable_name, new_value):
        self.values[variable_name] = new_value

    def get_value(self, variable_name):
        return self.values.get(variable_name)