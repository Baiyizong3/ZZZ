# !/usr/bin/env python
# -*-coding:gbk -*-

import os
from django.core.mail import EmailMultiAlternatives

os.environ['DJANGO_SETTINGS_MODULE'] = 'mysite.settings'

if __name__ == '__main__':   
    subject, from_email, to = '【面向智慧城市的遥感大数据智能解译平台】', '2454613667@qq.com', '51253901072@stu.ecnu.edu.cn'
    text_content = '''验证码{}用于邮箱身份验证，有效期10分钟，请勿泄露和转发。如非本人操作，请忽略此邮件'''.format(1111)
    html_content = '''
                    <p>{}：</p>
                    <p>验证码<u>{}</u>用于邮箱身份验证，有效期10分钟，请勿泄露和转发。如非本人操作，请忽略此邮件</p>
                    '''.format('jins',1111)
    msg = EmailMultiAlternatives(subject, text_content, from_email, [to])
    msg.attach_alternative(html_content, "text/html")
    msg.send()