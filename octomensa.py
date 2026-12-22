#!/bin/python
import bs4
import datetime
import hashlib
import json
import requests
import schedule
import subprocess
import sys
import time

from selenium import webdriver
from selenium.webdriver.common.by import By

from src.Arguments import *
from src.MenuItem import MenuItem
from src.MenuList import MenuList
from src.Constants import *
from src.Utilities import *


def main():
    """Entry point of the application. Retrieves command line arguments and sets up the application in either daemon or one-time mode. 
    """

    arguments = parse_command_arguments()

    # run in daemon mode if argument provided
    if arguments.daemon_timestring:
        schedule.every().day.at(arguments.daemon_timestring).do(
            every_weekday, arguments=arguments)
        print(
            f'Running in daemon mode, retrieval every day at {arguments.daemon_timestring}')
        if arguments.daemon_repeat_minutes > 0:
            print(
                f'Repeat retrieval and only notify on changes every {arguments.daemon_repeat_minutes} minutes until {arguments.daemon_repeat_end_time}')

        while True:
            schedule.run_pending()
            time.sleep(5)

    # run only once if daemon argument is not provided
    else:
        message, file_list = retrieve_and_compose(arguments)
        output_result(arguments, message, file_list)


def every_weekday(arguments):
    """Callback function invoked every day at the specified time string when in daemon mode, terminates directly when not a weekday as no menus are offered on the weekend.

    Arguments:
    arguments -- the command line arguments given to the application

    Return arguments:
    (none)
    """

    today = datetime.datetime.today().replace(
        hour=0, minute=0, second=0, microsecond=0)
    arguments.date = today.strftime('%Y-%m-%d') # update date to today to not retrieve menu of when program was started
    print(f'Everyday callback started on {today.strftime("%A, %d/%m/%y")}')

    if today.weekday() > 4:  # Saturday or Sunday
        print(f'Not a weekday. Skipping.')
        return

    message, file_list = retrieve_and_compose(arguments)
    output_result(arguments, message, file_list)
    message_hash = compute_message_hash(message)
    files_hash = compute_file_list_hash(file_list)
    print('Everyday callback terminated')

    if arguments.daemon_repeat_minutes > 0:
        schedule.every(arguments.daemon_repeat_minutes).minutes.until(arguments.daemon_repeat_end_time).do(
            callback_check_for_updates, arguments=arguments, message_hash=message_hash, files_hash=files_hash)
        print(
            f'Scheduled update checks in {arguments.daemon_repeat_minutes}-minute intervals until {arguments.daemon_repeat_end_time}')


def callback_check_for_updates(arguments, message_hash, files_hash):
    """Callback function invoked for an update check during a single day when in daemon mode.

    Arguments:
    arguments -- the command line arguments given to the application
    message_hash -- the previous message hash to compare against
    files_hash -- the previous file list hash to compare against

    Return arguments:
    (none)
    """
    print(
        f'Update check running at {datetime.datetime.today().strftime("%H:%M")}')
    message, file_list = retrieve_and_compose(arguments)
    new_message_hash = compute_message_hash(message)
    new_files_hash = compute_file_list_hash(file_list)

    if message_hash != new_message_hash or files_hash != new_files_hash:
        message = 'Update:\n' + message
        output_result(arguments, message, file_list)

    schedule.every(arguments.daemon_repeat_minutes).minutes.until(arguments.daemon_repeat_end_time).do(
        callback_check_for_updates, arguments=arguments, message_hash=new_message_hash, files_hash=new_files_hash)

    # cancels the execution of this job because a new one with potentially new hashes has been created
    return schedule.CancelJob


def retrieve_and_compose(arguments):
    """Starting point to retrieve the required menus based on the provided arguments. Triggers the download of menus, potentially in multiple languages, merges the outputs, and returns the result. 

    Arguments:
    arguments -- the command line arguments given to the application

    Return arguments:
    final_message -- a text message containing the result if screenshot mode is off
    final_file_list -- a list of files containing the screenshots if screenshot mode is on
    """

    # setup variables and directories
    if arguments.screenshot:
        prepare_output_directory(screenshot_directory)

    if arguments.lang == 'bi':
        languages_to_process = ['de', 'en']
    else:
        languages_to_process = [arguments.lang]

    # main part: iterate through languages and create desired results
    final_message = ''
    final_file_list = []
    for lang in languages_to_process:
        (message, file_path) = process_query_for_language(lang, arguments)
        final_message += message
        if len(file_path) > 0:
            final_file_list.append(file_path)

    # stich images together in bilingual mode
    if arguments.lang == 'bi' and arguments.screenshot:
        final_file_list = stitch_screenshots(final_file_list)

    return (final_message, final_file_list)


def output_result(arguments, message, file_list):
    """Outputs the generated result to the desired outlet.

    Arguments:
    arguments -- the command line arguments given to the application
    message -- message to be output
    file_list -- files to be output

    Return arguments:
    (none)
    """

    if message == '' and file_list == []:
        print('No menu available. Skipping output.')
        return

    # get Mattermost token if posting is active
    if arguments.channel_id:
        mattermost_token = open(os.path.join(
            subscript_path, '../secret/mattermost-token.txt'), 'r').readline().replace('\n', '')
        post_mattermost(mattermost_token, arguments.channel_id,
                        message, file_list)
    else:
        print(message, end='')  # omits newline symbol


def process_query_for_language(lang, arguments):
    """Retrieves the mensa menu for a single language based on the specified arguments.

    Arguments:
    lang -- the language in which the menus should be retrieved (either 'en' or 'de')
    arguments -- the remaining command line arguments that specify the selection criteria

    Return arguments:
    message -- the text message output resulting from the query (empty when screenshot mode is defined)
    file name -- a file name containing the screenshot resulting from the query (empty when text mode is defined)
    """

    if lang == 'en':  # different mensa IDs for English and German
        sub_url = plan_url.replace(
            '$(MENSA_ID)', mensa_names[arguments.mensa][2])
    elif lang == 'de':
        sub_url = plan_url.replace(
            '$(MENSA_ID)', mensa_names[arguments.mensa][3])

    # add date parameter to URL
    sub_url = sub_url.replace('$(DATE)', arguments.date)

    # set correct URL stem for language
    sub_url = sub_url.replace(
        '$(LANG_MODIFIER)', lang_modifiers[lang])

    soup = download_current_menu_data(
        sub_url, arguments.vegetarian, arguments.vegan, arguments.color, arguments.lang == 'bi')

    day_menu = get_menu(soup)

    # check if retrieved date matches the query (for non-existing menus, the website defaults to some date)
    if day_menu.date.strftime('%Y-%m-%d') == arguments.date:

        # output screenshot if this mode is selected
        if arguments.screenshot:
            screenshot_file_name = take_screenshot(
                lang, screenshot_directory, f'{arguments.mensa}-{arguments.date}')
            return ('', screenshot_file_name)

        # output text by default
        else:
            print_string = day_menu.__str__(
                lang_shorthand=lang, compact=not arguments.long, colored=arguments.color) + '\n'
            return (print_string, '')

    return ('', '')


def download_current_menu_data(suburl, vegetarian_only, vegan_only, color_highlight, add_row_padding):
    """Downloads the webpage containing the currently available menu data and filters it based on the provided parameters.

    Arguments:
    suburl -- the sub-URL pointing to the menu data of the desired location and language
    vegetarian_only -- boolean indicating to filter for vegetarian meals only
    vegan_only -- boolean indicating to filter for vegan meals only
    color_highlight -- boolean indicating to apply color highlighting for vegetarian and vegan meals on the webpage (relevant for screenshot mode)
    add_row_padding -- boolean indicating if all rows should be padded to have a height equal to two lines of dish description text (relevant for the alignment of dishes in bilingual screenshots with languages placed side-by-side)

    Return arguments:
    soup -- a BeautifulSoup object containing the downloaded and adjusted HTML source
    """

    # download additional files like css and js if they do not exist
    for filename in additional_files:
        if os.path.exists(os.path.join(download_site_dir, filename)):
            continue

        response = requests.get(os.path.join(base_url, filename))
        with open(os.path.join(download_site_dir, filename), 'wb+') as download_file:
            response.encoding = response.apparent_encoding
            download_file.write(response.text.encode('utf-8'))

    # download current plan
    response = requests.get(os.path.join(base_url, suburl))
    response.encoding = response.apparent_encoding

    if response.status_code == 200:
        soup = bs4.BeautifulSoup(response.text, 'html.parser')
        soup = filter_soup(soup, vegetarian_only, vegan_only)

        if color_highlight:
            soup = add_stylesheet_to_soup(
                soup, 'resources/css/custom_nutr_adjust.css')

        if add_row_padding:
            soup = add_stylesheet_to_soup(
                soup, 'resources/css/custom_table_height.css')

        with open(os.path.join(download_site_dir, download_site_name), 'wb') as download_file:
            download_file.write(str(soup).encode('utf-8'))

        return soup

    else:
        print(
            f'Error retrieving page. Response code is: {response.status_code}')
        sys.exit(1)


def filter_soup(soup, vegetarian_only, vegan_only):
    """Filters the downloaded HTML page by removing unnecessary elements and selecting vegetarian or vegan meals only if requested.

    Arguments:
    soup -- the BeautifulSoup object containing the downloaded HTML source
    vegetarian_only -- boolean indicating to filter for vegetarian meals only
    vegan_only -- boolean indicating to filter for vegan meals only

    Return arguments:
    soup -- a modified BeautifulSoup object with the desired filters applied
    """

    elements_to_remove = []

    # remove unnecessary elements blocking screenshots
    script_tags = soup.find_all('script')
    elements_to_remove += script_tags

    elements_to_remove.append(soup.find('header'))
    elements_to_remove.append(soup.find('div', 'wp-block-cover'))  # header
    elements_to_remove.append(soup.find('form', 'msp-mensa-form'))
    # headline saying which price is for which person
    elements_to_remove.append(soup.find('div', 'msp-plan-entry'))
    elements_to_remove.append(soup.find('div', 'msp-header'))
    elements_to_remove.append(soup.find('div', 'msp-filter'))
    elements_to_remove.append(soup.find('div', 'msp-legende'))
    elements_to_remove.append(soup.find('div', 'wp-block-cover alignfull'))

    # check if dishes have to be removed due to filter
    for menu_item_node in soup.find_all('li', 'msp-gericht'):
        if vegan_only and not 'msp-diet-vegan' in menu_item_node['class']:
            elements_to_remove.append(menu_item_node)
        elif vegetarian_only and (not 'msp-diet-olv' in menu_item_node['class'] and not 'msp-diet-vegan' in menu_item_node['class']):
            elements_to_remove.append(menu_item_node)

    # remove identified elements
    for element in elements_to_remove:
        element.decompose()

    return soup


def add_stylesheet_to_soup(soup, path):
    """Links another stylesheet to the downloaded HTML source.

    Arguments:
    soup -- the BeautifulSoup object containing the downloaded HTML source
    path -- the relative path to the stylesheet

    Return arguments:
    soup -- a modified BeautifulSoup object with the stylesheet added
    """

    head_tag = soup.find('head')
    link_tag = soup.new_tag('link', rel='stylesheet',
                            href=path)
    head_tag.append(link_tag)
    return soup


def get_menu(soup):
    """Parses the soup for all dishes available on that day.

    Arguments:
    soup -- the BeautifulSoup object containing the downloaded HTML source

    Return arguments:
    day_menu -- an instance of MenuList representing the dishes on that day
    """

    date_bar_node = soup.find('ul', 'msp-tab-list')
    active_bar_node = date_bar_node.find('li', 'msp-tab--active')
    date_url = active_bar_node.find('a')['href']
    date_position = date_url.find('msp_day')
    date_string = date_url[date_position+8:date_position+18]
    datetime_object = datetime.datetime.strptime(
        date_string, date_format_input)
    day_menu = MenuList(datetime_object)

    menu_table = soup.find('div', 'msp-plan')

    for menu_item_row in menu_table.find_all('li', 'msp-gericht'):
        item_type = get_text_or_default(menu_item_row.find(
            'strong', 'msp-gericht-kategorie'), 'Uncategorized')
        item_description = get_text_or_default(
            menu_item_row.find('span', 'msp-gericht-name'))
        item_description = ' '.join(item_description.split(' '))
        item_type = item_type.replace(':', '')
        item_price = get_text_or_default(
            menu_item_row.find('span', 'msp-preis-student'))
        vegetarian = 'msp-diet-olv' in menu_item_row['class']
        vegan = 'msp-diet-vegan' in menu_item_row['class']

        menu_item = MenuItem(item_type, item_description,
                             item_price, vegetarian, vegan)
        day_menu.menu_items.append(menu_item)

    return day_menu


def get_text_or_default(html, default=""):
    """Gets the clean text out of the provided HTML tag by removing allergene letters and other undesired characters.

    Arguments:
    html -- the node from which the text should be extracted
    default -- the text to return when no text can be extracted

    Return arguments:
    return_string -- the retrieved string
    """

    return_string = ""

    try:
        # remove letters in <sup>-tag (allergene letters)
        copy_html = html
        for tag in copy_html.find_all('sup'):
            tag.replace_with('')

        return_string = copy_html.get_text()

        # clean input string for undesired characters
        return_string = return_string.replace('\n', '')
        return_string = return_string.replace('+', '')

        # remove duplicate spaces
        return_string = ' '.join(return_string.split())
    except:
        return_string = default

    return return_string


def take_screenshot(lang, output_dir, filename_prefix):
    """Creates a screenshot of the currently downloaded menu plan

    Arguments:
    lang -- a language indicator used in the filename of the output
    output_dir -- the directory to write the screenshot to
    filename_prefix -- a prefix to be applied to the filename

    Return arguments:
    screenshot_file_path -- the path to the created screenshot, including its file name
    """

    options = webdriver.FirefoxOptions()
    options.add_argument("--width=3840")
    options.add_argument("--height=2160")
    options.add_argument("--headless")
    browser = webdriver.Firefox(options=options)
    browser.get('file://' + os.path.join(download_site_dir, download_site_name))
    menu_root_node = browser.find_element(
        By.CSS_SELECTOR, '.msp-plan')

    file_name = f'{filename_prefix}-{lang}'
    file_path = f'{output_dir}/{file_name}.png'
    menu_root_node.screenshot(file_path)

    browser.quit()
    return file_path


def stitch_screenshots(screenshot_list):
    """In bilingual mode, stiches the german and the english menu screenshots together in one file by using imagemagick's montage tool.

    arguments:
    screenshot_list -- a list of screenshots created with take_screenshots(), where each filename ending with '-de' should have a corresponding file ending in '-en'

    return arguments:
    output_file_list -- a list of filenames of the stitched screenshot files
    """

    output_file_list = []

    for file_name in screenshot_list:
        if '-de.png' in file_name:
            second_file_name = file_name.replace('-de.png', '-en.png')
            stitched_file_name = file_name.replace('-de.png', '-bi.png')
            subprocess.run(['montage', file_name, second_file_name, '-tile', '2x1', '-geometry',
                           '+7+0', '-gravity', 'North', '-background', 'none', stitched_file_name])
            output_file_list.append(stitched_file_name)

    return output_file_list


def post_mattermost(token, channel_id, message, attachments=[]):
    """Posts the provided parameters to the configured Mattermost server.

    Arguments:
    token -- the access token to access the Mattermost server
    channel_id -- the ID of the Mattermost channel to post in
    message -- the text message to be posted
    attachments -- the files to be attached to the message (5 maximum)

    Return arguments:
    (none)
    """

    if len(attachments) > 5:  # terminate when too many attachments are provided
        print('Error: Upload of more than five attachments is not supported by Mattermost')
        sys.exit(1)
    elif len(attachments) == 0 and message == '':  # return when nothing to post
        return

    session = requests.Session()
    session.headers.update({"Authorization": f"Bearer {token}"})

    upload_file_ids = []

    for file_name in attachments:
        upload_form_data = {
            'channel_id': ('', channel_id),
            'client_ids': ('', file_name),
            'files': (open(file_name, 'rb')),
        }
        response = session.post(mattermost_upload_url, files=upload_form_data)
        upload_file_ids.append(response.json()['file_infos'][0]['id'])

    post_data = {
        'channel_id': channel_id,
        'message': message,
        'file_ids': upload_file_ids
    }
    response = session.post(mattermost_post_url, data=json.dumps(post_data))


def compute_message_hash(message):
    """Computes the SHA-1 hash of a message.

    Arguments:
    message -- the message to hash

    Return arguments:
    hash -- the SHA-1 hash of the message
    """
    return hashlib.sha1(bytes(message, 'utf-8')).hexdigest()


def compute_file_list_hash(file_list):
    """Computes the combined SHA-1 hash of all files in the file list.

    Arguments:
    file_list -- the list of files to hash

    Return arguments:
    hash -- the combined SHA-1 hash of all files
    """
    concat_hashes = ''

    for file_name in file_list:
        file_handle = open(file_name, 'rb')
        file_hash = hashlib.sha1(file_handle.read()).hexdigest()
        concat_hashes += file_hash
        file_handle.close()

    return hashlib.sha1(bytes(concat_hashes, 'utf-8')).hexdigest()


if __name__ == '__main__':
    main()
