# Raspberry Pi Auto Recorder

[English](README.md)

Raspberry Pi カメラモジュールを使用した連続ビデオ録画のシンプルなシステム

## 要件

- `rpicam-vid` が利用可能
- Python 3.11 以降

## 設定

**config.json**

| キー                    | 説明                                                           |
| ----------------------- | -------------------------------------------------------------- |
| `storage_path`          | 録画ファイルを保存するディレクトリ（自動作成）                 |
| `segment_minutes`       | ファイルごとの録画時間（分単位）。0 = 無制限                   |
| `retention_generations` | 保持する最新ファイルの数                                       |
| `width` / `height`      | 録画解像度（例: 1920x1080 または 4056x3040）                   |
| `framerate`             | フレームレート（例: 30）                                       |
| `bitrate`               | 出力ビットレート（省略時はエンコーダーが決定）                 |
| `codec` / `profile`     | `rpicam-vid` のコーデック/プロファイル（例: `h264` / `video`） |
| `extra_args`            | 追加の CLI 引数。                                              |
| `log_level`             | ログレベル                                                     |

※ 出力形式は MPEG-TS（.ts）に固定

## 使用方法

```bash
python3 recorder.py
```

## 動作確認

下記コマンドを実行後、output ディレクトリに .ts ファイルが保存されていることを確認できます。

```bash
timeout 5 python3 recorder.py
```

## 自動起動設定

スクリプトを実行し、systemd サービスの登録を行うことができます。

```bash
bash setup-systemd.sh
```

サービス登録後、自動起動設定を行います。

```bash
sudo systemctl start recorder.service
sudo systemctl enable recorder.service
```

## ログ

logs/recorder.log に書き出されます。
ログレベルは config.json で設定できます。

- `DEBUG`
- `INFO`
- `WARNING`
- `ERROR`
