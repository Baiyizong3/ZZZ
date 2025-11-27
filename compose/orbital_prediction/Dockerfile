FROM continuumio/miniconda3:22.11.1

MAINTAINER jins<51253901072@stu.ecnu.edu.cn>

ENV PYTHONUNBUFFERED 1
RUN mkdir /code
WORKDIR /code

RUN conda install -c conda-forge sgp4==2.22 \
	astropy==5.2.2 \
  pandas==2.0.2 \
  geopandas==0.12.1 \
  timezonefinder==6.2.0 \
	SQLAlchemy==1.4.42 \
  psycopg2==2.9.3 \
  pytz==2023.3 \
  requests==2.31.0 \
  pyproj==3.5.0 \
  geoalchemy2==0.13.1 \
	&& conda clean --all -y

CMD echo "orbital_prediction__success!"