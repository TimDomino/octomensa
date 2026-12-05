
![](logo.png "OctoMensa Logo")
# OctoMensa - What's on the Menu?

Your favorite command-line tool for finding out what's on the menu at all of Aachen's finest dining places. Adjusted for the website update in December 2026.

![](teaser.png "OctoMensa Teaser Screenshot")

## Usage Examples

Print today's menu (or the menu of the next business day) at Mensa Academica:
```
python octomensa.py -m acad
```

Color the output to highlight vegetarian and vegan dishes:
```
python octomensa.py -m acad -c
```

Print the menu of a particular date, defaults to today's menu if invalid or not available:
```
python octomensa.py -m acad --date YYYY-MM-DD
```

Print today's menu in German, filtered for vegetarian dishes only:
```
python octomensa.py -m acad -lg de -v
```

Make a screenshot of the previous query as it is seen on the website:
```
python octomensa.py -m acad -lg de -v -s
```

Add differently colored backgrounds for vegetarian and vegan dishes in the screenshot:
```
python octomensa.py -m acad -lg de -v -s -c
```

Get today's menu as a bilingual screenshot, placing German and English side-by-side:
```
python octomensa.py -m acad -lg bi -s
```

Upload the result of the previous query into the channel with ID _1234_ on the configured Mattermost server:
```
python octomensa.py -m acad -lg bi -s -u 1234
```

Run the script in daemon mode, designed to generate the specified output every day at the specified time:
```
python octomensa.py -m acad -lg bi -s -u 1234 -d 08:00
```

Get the full description of all parameters as on the bottom of this page:
```
python octomensa.py -h
```


## Installation
The Python script requires a few packages as dependencies to be installed with `pip` as well as two tools available on the host machine for generating screenshots. To simplify the installation, a Docker container is provided in the repository. Change the last line of `Dockerfile` to match your desired options, and you are good to go.

If you want to go the manual route, the requirements are as follows:

### pip Packages
A full snapshot of the required packages is provided in `requirements.txt`. However, with a default installation of Python 3.14, it is sufficient to install:

```
pip install requests bs4 schedule selenium termcolor
```


### Host Packages
The host system requires the `firefox-esr` release to allow the creation of a virtual browser for taking screenshots, as well as the `montage` tool (part of ImageMagick) to stitch German and English screenshots together in bilingual mode. On a Debian-based system, for example, run:

```
sudo apt install firefox-esr imagemagick
```

If you do not plan to use the screenshot mode at all, you can skip these two requirements.

## Mattermost Connection

If you would like to upload the retrieved menu(s) to your Mattermost server (`-u` flag), perform the following steps:

 1. Provide the URL to your Mattermost server in the `mattermost_server_url` field in `src/Constants.py`
 2. Create a file `secret/mattermost-token.txt` relative to the root directory of the repository containing your personal API access token to be used for authentication
 3. Append `-u CHANNEL_ID` when running the script to upload the result to the provided channel instead of printing it on the terminal 

## Full Usage Help
```
usage: octomensa.py [-h] [-m {vita,acad,ahor,temp,baye,kmac,eupe,sued,juel}]
                    [-p [NUM_PAST]] [-f [NUM_FUTURE]] [-o NUM_OFFSET] [-v]
                    [-vv] [-l] [-c] [-lg {en,de,bi}] [-s] [-u UPLOAD]
                    [-d DAEMON_TIMESTRING]

OctoMensa: Your favorite command-line tool for finding out what's on the menu
at all of Aachen's finest dining places

options:
  -h, --help            show this help message and exit
  -m, --mensa {vita,acad,ahor,temp,baye,kmac,eupe,sued,juel}
                        the mensa to retrieve the menu for, default is 'vita'
  --date DATE           get menu for date in format YYYY-MM-DD, default is today or the next day
                        with a menu, which is also selected if the parameter is present but invalid
  -v, --vegetarian      only show vegetarian options
  -vv, --vegan          only show vegan options
  -l, --long            use long instead of compact output, including dish
                        category
  -c, --color           use colored output, default is false
  -lg, --lang {en,de,bi}
                        select the language to retrieve, default is 'en'
  -s, --screenshot      save a screenshot of each selected menu
  -u, --upload UPLOAD   upload the result to Mattermost, takes the channel ID
                        as parameter
  -d, --daemon DAEMON_TIMESTRING
                        run as daemon to retrieve plan every day at the given
                        clock time string, e.g., 08:00
  -dmin, --daemon-repeat-minutes DAEMON_REPEAT_MINUTES
                        when in daemon mode, interval in which the menu should be checked for updates,
                        default is -1 for never
  -dend, --daemon-repeat-end-time DAEMON_REPEAT_END_TIME
                        when in daemon mode, clock time string until which repetition should run, default
                        is 23:59

Available locations are Mensa Vita (vita), Mensa Academica (acad), Mensa
Ahornstraße (ahor), Bistro Templergraben (temp), Mensa Bayernallee (baye),
Mensa KMAC (kmac), Mensa Eupener Straße (eupe), Mensa Südpark (sued), Mensa
Jülich (juel)

```

## License
This software is provided under the MIT license, see `LICENSE.txt`.