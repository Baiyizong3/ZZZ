#创建 Docker TLS 证书
#!/bin/bash

#相关配置信息
SERVER="49.52.30.133"
PASSWORD="kewei2023"
COUNTRY="CN"
# 省份
STATE="Shanghai"
CITY="Shanghai"
# 公司名称
ORGANIZATION="ECNU"
ORGANIZATIONAL_UNIT="ECNU"
EMAIL="rj.ji@stu.ecnu.edu.cn"

###开始生成文件###
echo "开始生成文件"

#切换到生产密钥的目录
mkdir -p /etc/docker/ssl
cd /etc/docker/ssl
#生成ca私钥(使用aes256加密)
openssl genrsa -aes256 -passout pass:$PASSWORD  -out ca-key.pem 4096
#生成ca证书，填写配置信息
openssl req -new -x509 -passin "pass:$PASSWORD" -days 3650 -key ca-key.pem -sha256 -out ca.pem -subj "/C=$COUNTRY/ST=$STATE/L=$CITY/O=$ORGANIZATION/OU=$ORGANIZATIONAL_UNIT/CN=$SERVER/emailAddress=$EMAIL"

#生成server证书私钥文件
openssl genrsa -out server-key.pem 4096
#生成server证书请求文件
openssl req -subj "/CN=$SERVER" -sha256 -new -key server-key.pem -out server.csr

#重点说一下这（大坑），如果你的服务器没有域名。
#则需要这一步以及在下一步的时候把extfile.cnf写入到证书，不然会报错
echo subjectAltName = IP:"$SERVER" > extfile.cnf
#如果你的服务器有域名，那么就不需要这一步，直接在下一步的时候把extfile.cnf写入到证书就可以了
#echo subjectAltName = DNS:"$SERVER",IP:"$SERVER" > extfile.cnf

#写入扩展信息
sh -c 'echo "extendedKeyUsage = serverAuth" >> extfile.cnf'

#使用CA证书及CA密钥以及上面的server证书请求文件进行签发，生成server自签证书
openssl x509 -req -days 3650 -sha256 -in server.csr -CA ca.pem -CAkey ca-key.pem -passin "pass:$PASSWORD" -CAcreateserial -extfile extfile.cnf  -out server-cert.pem

#生成client证书RSA私钥文件
openssl genrsa -out key.pem 4096
#生成client证书请求文件
openssl req -subj '/CN=client' -new -key key.pem -out client.csr

sh -c 'echo "extendedKeyUsage=clientAuth" > extfile-client.cnf'
#生成client自签证书（根据上面的client私钥文件、client证书请求文件生成）
openssl x509 -req -days 3650 -sha256 -in client.csr -CA ca.pem -CAkey ca-key.pem  -passin "pass:$PASSWORD" -CAcreateserial -out cert.pem  -extfile extfile-client.cnf

#更改密钥权限
chmod 0400 ca-key.pem key.pem server-key.pem
#更改密钥权限
chmod 0444 ca.pem server-cert.pem cert.pem
#删除无用文件
rm client.csr server.csr extfile-client.cnf extfile.cnf

echo "生成文件完成"
###生成结束###