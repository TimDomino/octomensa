import os

# file paths
subscript_path = os.path.dirname(__file__)
screenshot_directory = os.path.join(subscript_path, '../output/')
download_site_dir = os.path.join(subscript_path, '../site')
download_site_name = 'mensa.html'

# settings related to data source
base_url = 'https://www.studierendenwerk-aachen.de/'
plan_url = '$(LANG_MODIFIER)/?msp_mensa=$(MENSA_ID)&msp_day=$(DATE)#msp-speiseplan-auswahl'
additional_files = []  # files to download for website styling
lang_modifiers = {'en': 'en/food', 'de': 'essen'}

# all mensas: shorthand, full name, ID English, ID German
mensa_names = {'vita': ('vita', 'Mensa Vita', '6924', '3361'),
               'acad': ('academica', 'Mensa Academica', '7085', '3366'),
               'ahor': ('ahornstrasse', 'Mensa Ahornstraße', '7088', '3363'),
               'temp': ('templergraben', 'Bistro Templergraben', '7084', '6138'),
               'baye': ('bayernallee', 'Mensa Bayernallee', '7086', '3365'),
               'kmac': ('kmac', 'Mensa KMAC', '7091', '3359'),
               'eupe': ('eupenerstrasse', 'Mensa Eupener Straße', '7089', '3362'),
               'sued': ('suedpark', 'Mensa Südpark', '7090', '3360'),
               'juel': ('juelich', 'Mensa Jülich', '7087', '3364')}

weekdays = {'en': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'],
            'de': ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag']}
date_format_input = '%Y-%m-%d'
date_format_output = '%d.%m.%Y'

# settings related to Mattermost connection
mattermost_server_url = 'https://mattermost.vr.rwth-aachen.de/'
mattermost_post_url = os.path.join(mattermost_server_url, 'api/v4/posts')
mattermost_upload_url = os.path.join(mattermost_server_url, 'api/v4/files')
