FROM kartoza/geoserver:2

MAINTAINER jins<51253901072@stu.ecnu.edu.cn>

ENV S3_PROPERTIES_LOCATION /opt/geoserver/data_dir/s3.properties

ENV JAVA_OPTS -Ds3.properties.location=$S3_PROPERTIES_LOCATION

ENV AWS-REGION=us-east-1

COPY s3.properties /opt/geoserver/data_dir/s3.properties

COPY plugin/* /usr/local/tomcat/webapps/geoserver/WEB-INF/lib

