
import json
import os

class ConfigLoader:
    def __init__(self, config_path="config/default.json"):
        self.config_path = config_path
        self._config = {}
        self.load()

    def load(self):
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"Config file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            self._config = json.load(f)

    def get(self, section, key=None, default=None):
        """
        Retrieve a config value.
        Usage: 
            config.get('system') -> returns entire system dict
            config.get('system', 'mode') -> returns 'REAL'
        """
        if section not in self._config:
            return default
        
        if key is None:
            return self._config[section]
        
        return self._config[section].get(key, default)

    def is_test_mode(self):
        return self.get("adsb_out", "test_mode", False)
