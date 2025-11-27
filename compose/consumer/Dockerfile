FROM continuumio/miniconda3:22.11.1

MAINTAINER jins<51253901072@stu.ecnu.edu.cn>

ENV PYTHONUNBUFFERED 1
RUN mkdir /code
WORKDIR /code

RUN conda install -c conda-forge \
  python-on-whales==0.64.3 \
  redis-py==5.0.1 \
  && conda clean --all -y

CMD echo "consumer__success!"