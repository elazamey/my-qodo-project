#!/bin/bash
echo "بدء تشغيل نظام Qodo..."
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
echo "تم التثبيت بنجاح!"
