# import json
# import os

# class ConfigLoader:
#     def __init__(self, config_file='sites_config.json'):
#         """
#         Configuration file ko load karta hai.
#         Args:
#             config_file (str): JSON config file ka naam.
#         """
#         self.config_path = config_file
#         self.config_data = self._load_config()

#     def _load_config(self):
#         """
#         JSON config file ko read karta hai.
#         Returns:
#             dict: Loaded configuration data.
#         Raises:
#             FileNotFoundError: Agar config file na mile.
#             json.JSONDecodeError: Agar JSON invalid ho.
#         """
#         if not os.path.exists(self.config_path):
#             raise FileNotFoundError(f"Configuration file not found at: {self.config_path}")
#         try:
#             with open(self.config_path, 'r', encoding='utf-8') as f:
#                 return json.load(f)
#         except json.JSONDecodeError as e:
#             raise json.JSONDecodeError(f"Invalid JSON in config file {self.config_path}: {e}")

#     def get_site_config(self, site_name):
#         """
#         Ek specific website ki configuration return karta hai.
#         Args:
#             site_name (str): Website ka naam (e.g., 'hhc', 'daraz').
#         Returns:
#             dict: Us website ki configuration.
#         Raises:
#             ValueError: Agar requested site config mein na ho.
#         """
#         if site_name not in self.config_data:
#             raise ValueError(f"Site '{site_name}' configuration not found in {self.config_path}")
#         return self.config_data[site_name]

# # --- Example Usage (Optional, for testing) ---
# if __name__ == "__main__":
#     try:
#         config_loader = ConfigLoader()
#         hhc_config = config_loader.get_site_config('hhc')
#         print("HHC Config Loaded Successfully:")
#         print(json.dumps(hhc_config, indent=2))

#         # Test for a non-existent site
#         # daraz_config = config_loader.get_site_config('daraz')

#     except FileNotFoundError as e:
#         print(f"Error: {e}")
#     except json.JSONDecodeError as e:
#         print(f"Error: {e}")
#     except ValueError as e:
#         print(f"Error: {e}")
# 📂 config_loader.py
# Centralized Configuration Loader — HHC_SCRAPER Enterprise Edition
# Features: Fail-safe JSON decoding, Type-annotated schema, and Logger integration.

import json
import os
from typing import Any, Dict

# Centralized Logger Integration
from logger_config import get_logger

logger = get_logger(__name__)


class ConfigLoader:
    """
    Safely reads, validates, and serves site-specific configurations
    from local JSON configuration files.
    """

    def __init__(self, config_file: str = "sites_config.json"):
        self.config_path = config_file
        self.config_data: Dict[str, Any] = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """
        Parses and returns the root configuration dictionary.
        """
        if not os.path.exists(self.config_path):
            error_msg = f"Configuration file not found at path: '{self.config_path}'"
            logger.error("❌ %s", error_msg)
            raise FileNotFoundError(error_msg)

        try:
            with open(self.config_path, mode="r", encoding="utf-8") as f:
                data = json.load(f)
                logger.info("⚙️ [ConfigLoader] Loaded configuration from '%s'.", self.config_path)
                return data
        except json.JSONDecodeError as e:
            logger.exception("❌ Corrupted JSON structure in '%s': %s", self.config_path, e)
            raise ValueError(f"Invalid JSON formatting in config file '{self.config_path}': {e}") from e
        except Exception as e:
            logger.exception("❌ Unexpected error reading '%s': %s", self.config_path, e)
            raise

    def get_site_config(self, site_name: str) -> Dict[str, Any]:
        """
        Retrieves configuration node for a specific target site (e.g., 'hhc').
        """
        if site_name not in self.config_data:
            error_msg = f"Site target '{site_name}' not defined in '{self.config_path}'."
            logger.error("❌ %s", error_msg)
            raise KeyError(error_msg)

        return self.config_data[site_name]


# ================================================================
# 🧪 LOCAL CLI TESTING
# ================================================================
if __name__ == "__main__":
    from logger_config import setup_logging

    setup_logging()
    try:
        loader = ConfigLoader()
        hhc_conf = loader.get_site_config("hhc")
        logger.info("✅ Verified 'hhc' base URL: %s", hhc_conf.get("base_url"))
    except Exception as ex:
        logger.exception("Test failed: %s", ex)