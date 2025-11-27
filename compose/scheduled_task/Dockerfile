FROM continuumio/miniconda3:22.11.1

MAINTAINER jins<51253901072@stu.ecnu.edu.cn>

ENV PYTHONUNBUFFERED 1
RUN mkdir /code
WORKDIR /code

RUN apt-get update && apt-get install -y \
  cron \
  && rm -rf /var/lib/apt/lists/*

RUN conda install -c conda-forge sgp4==2.22 \
	astropy==5.2.2 \
  pandas==2.0.2 \
  timezonefinder==6.2.0 \
	SQLAlchemy==1.4.42 \
  psycopg2==2.9.3 \
  botocore==1.29.9 \
  boto3==1.26.9 \
  pytz==2023.3 \
  requests==2.31.0 \
  redis-py==5.0.1 \
	&& conda clean --all -y
 
# RUN crontab -l | { cat; echo "5 18 * * * bash /etc/crontabs/updata_day_by_day.sh"; } | crontab -
# RUN crontab -l | { cat; echo "3 18 * * * bash /etc/crontabs/miniosize_sta.sh"; } | crontab -

CMD echo "scheduled_task__success!"