import json
import os

class ConfigLoader:
    def __init__(self, config_file='sites_config.json'):
        """
        Configuration file ko load karta hai.
        Args:
            config_file (str): JSON config file ka naam.
        """
        self.config_path = config_file
        self.config_data = self._load_config()

    def _load_config(self):
        """
        JSON config file ko read karta hai.
        Returns:
            dict: Loaded configuration data.
        Raises:
            FileNotFoundError: Agar config file na mile.
            json.JSONDecodeError: Agar JSON invalid ho.
        """
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"Configuration file not found at: {self.config_path}")
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(f"Invalid JSON in config file {self.config_path}: {e}")

    def get_site_config(self, site_name):
        """
        Ek specific website ki configuration return karta hai.
        Args:
            site_name (str): Website ka naam (e.g., 'hhc', 'daraz').
        Returns:
            dict: Us website ki configuration.
        Raises:
            ValueError: Agar requested site config mein na ho.
        """
        if site_name not in self.config_data:
            raise ValueError(f"Site '{site_name}' configuration not found in {self.config_path}")
        return self.config_data[site_name]

# --- Example Usage (Optional, for testing) ---
if __name__ == "__main__":
    try:
        config_loader = ConfigLoader()
        hhc_config = config_loader.get_site_config('hhc')
        print("HHC Config Loaded Successfully:")
        print(json.dumps(hhc_config, indent=2))

        # Test for a non-existent site
        # daraz_config = config_loader.get_site_config('daraz')

    except FileNotFoundError as e:
        print(f"Error: {e}")
    except json.JSONDecodeError as e:
        print(f"Error: {e}")
    except ValueError as e:
        print(f"Error: {e}")