FROM python:3.14
WORKDIR /app

RUN pip install --upgrade pip

COPY requirements.txt /app/

RUN pip install --no-cache-dir -r requirements.txt

RUN apt update -y
RUN apt install -y firefox-esr

COPY octomensa.py /app/octomensa.py
COPY src /app/src
COPY site /app/site
COPY secret /app/secret

CMD python -u octomensa.py -lg bi -c -su 15tjecufht8s5mxcrt3u967cyy -d 09:00 -dmin 30 -dend 11:15
