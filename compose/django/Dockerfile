FROM continuumio/miniconda3:22.11.1

MAINTAINER jins<51253901072@stu.ecnu.edu.cn>

ENV PYTHONUNBUFFERED 1
RUN mkdir /code
WORKDIR /code

RUN apt update && \
    apt-get install -y software-properties-common && \
    add-apt-repository non-free && \
    apt-get update && \
    apt install -y unrar && \
    rm -rf /var/lib/apt/lists/*

RUN conda install -c conda-forge \
  GDAL==3.4.3 \
  Django==4.1.3 \
  djangorestframework==3.14.0 \
  channels==4.0.0 \
  daphne=4.0.0 \  
  geojson==2.5.0 \
  numpy==1.23.4 \
  django-cors-headers==3.13.0 \
  botocore==1.29.9 \
  boto3==1.26.9 \
  SQLAlchemy==1.4.42 \
  psycopg2==2.9.3 \
  docker-py==5.0.3 \
  gcc==12.1.0 \
  geopandas==0.12.1 \
  python-on-whales==0.64.3 \
  redis-py==5.0.1 \
  markdown==3.5.1 \
  email-validator==2.1.0.post1 \
  python-keycloak==4.2.0 \
  pandas==2.1 \
  && conda clean --all -y
  
RUN pip install --no-cache-dir \
  django-redis==4.7.0 \
  django-simple-captcha==0.5.20 \
  channels-redis[cryptography]==4.1.0 \
  drf-chunked-upload==0.6.0

CMD echo "django__success!"
