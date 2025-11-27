FROM hub.3sobs.cn:6001/kewei2023/base_onnx:0.1

ENV DEBIAN_FRONTEND=noninteractive

RUN . ~/.bashrc &&\
    mamba activate base && \
    pip3 install opencv-python-headless==4.6.0.66 dask==2024.5.0 py6s==1.9.2

COPY . /code