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

RUN conda install -c conda-forge GDAL==3.4.3 \
  numpy==1.23.4 \
  geopandas==0.12.1 \
  Shapely==1.8.5 \
  SQLAlchemy==1.4.42 \
  Pillow==9.2.0 \
  botocore==1.29.9 \
  boto3==1.26.9 \
  lxml==4.9.1 \
  click==8.1.3 \
  psycopg2==2.9.3 \
  geoalchemy2==0.13.1 \
  pandas==2.1 \
  && conda clean --all -y
  
RUN pip install --no-cache-dir \
  rarfile==4.0 \
  unrar==0.4
  
CMD echo "insert__success!"

