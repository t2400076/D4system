# D4system

## DB設定
(whitenoiseを自環境で削除 or pipインストールしないと自環境で動かない)  
- python3 manage.py check  
- python3 manage.py makemigrations  
- python3 manage.py migrate  

## アプリの開始
python3 manage.py runserver


# デプロイ時の操作
setting.pyにて  
- MIDDLEWARE の　 #"whitenoise.middleware.WhiteNoiseMiddleware",のコメントアウトを外す  
- STORAGES の  
    ```
    #"staticfiles": {
    #    "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    #},
    ```  
    これのコメントアウトは外す
- STORAGES の  
    ```
   "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
    ```
    これを削除


- .envのファイルをmyprojectディレクトリに作成し、.env.exampleの内容をコピーメールアドレスとパスワードを入れる
    
# 導入ライブラリ
- python -m pip install -r requirements.txt
