FROM continuumio/miniconda3:22.11.1

MAINTAINER jins<51253901072@stu.ecnu.edu.cn>

ENV PYTHONUNBUFFERED 1
RUN mkdir /code

COPY / /code/

WORKDIR /code

RUN conda install -c conda-forge GDAL==3.4.3 \
	click==8.1.3 \
	SQLAlchemy==1.4.42 \
	geoalchemy2==0.13.0 \
	boto3==1.26.9 \
	botocore==1.29.9 \
  psycopg2==2.9.3 \
  gcc==12.1.0 \
  pytz==2023.3 \
  Pillow==9.2.0 \
  geopandas==0.12.1 \
	&& conda clean --all -y

CMD echo "rpc__success!"