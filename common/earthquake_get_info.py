# JSON形式のデータの読み込み・変換・保存
import json
import time
import logging
from datetime import timedelta

from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from common.models import Alerm_info

#対象地域のパス
CONFIG_PATH = Path(__file__).resolve().parent / "earthquake_data" / "place.json"
MOCK_CONFIG_PATH = Path(__file__).resolve().parent / "earthquake_data" / "config"
MOCK_DATA_PATH = Path(__file__).resolve().parent / "earthquake_data" / "earthquake_mock.json"
logger = logging.getLogger(__name__)

#地震確認の失敗(形式等)
class EarthquakeFetchError(RuntimeError):
    pass

INTENSITY_MAP = {
    "5-": "5弱",
    "5+": "5強",
    "6-": "6弱",
    "6+": "6強",
}

# 受け取ったデータをリスト型（list）に　必要？
def to_list(value):
    if value is None:
        return []

    if isinstance(value, list):
        return value

    return [value]

#地震情報の変換、5+、5強
def format_intensity(value):
    if value is None or value == "":
        return "不明"

    value = str(value)

    return INTENSITY_MAP.get(value, value)


def intensity_value(value):
    """震度を比較用の数値に変換する。判定できない値はNoneを返す。"""
    values = {
        "1": 1.0,
        "2": 2.0,
        "3": 3.0,
        "4": 4.0,
        "5-": 5.0,
        "5+": 5.0,
        "6-": 6.0,
        "6+": 6.0,
        "7": 7.0,
    }
    #値が空欄
    if value is None or value == "":
        return None
    value = str(value)
    if value in values:
        return values[value]
    #変換して返す
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

#地震の大きさが少なくとも4以上
def is_intensity_at_least(value, minimum=4):
    current = intensity_value(value)
    return current is not None and current >= minimum


def is_alert_registered(origin_time):
    #文字列をdatetime型に変換する
    if isinstance(origin_time, str):
        origin_time = parse_datetime(origin_time)
    #時刻が取得できなかった場合
    if origin_time is None:
        return False
    #タイムゾーンを付与する
    if timezone.is_naive(origin_time):
        origin_time = timezone.make_aware(origin_time)

    #マイクロ秒の切り捨てをする
    second_start = origin_time.replace(microsecond=0)
    
    # データベースの検索
    alert_exists = Alerm_info.objects.filter(
        earthquake_place_time__gte=second_start,
        earthquake_place_time__lt=second_start + timedelta(seconds=1),
    ).exists()

    # 検索結果を返す
    return alert_exists

#地震を設定しているファイルを読み込む
def load_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError) as exc:
        raise EarthquakeFetchError("地震情報の設定を読み込めませんでした。") from exc


# configのmock設定を読み取る
def use_mock_data():
    try:
        for line in MOCK_CONFIG_PATH.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("Earthquake"):
                return line.split("=", 1)[1].strip() == "False"
    except (OSError, IndexError) as exc:
        raise EarthquakeFetchError("地震モードの設定を読み込めませんでした。") from exc
    raise EarthquakeFetchError("Earthquake の設定が見つかりません。")

# mockデータを読み取る
def load_mock_data():
    try:
        with MOCK_DATA_PATH.open(encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError) as exc:
        raise EarthquakeFetchError("地震モックデータを読み込めませんでした。") from exc

# mockデータを整形する
def make_mock_earthquake(data):
    observation = data.get("Body", {}).get("Intensity", {}).get("Observation", {})
    maximum = observation.get("MaxInt")
    regions = []
    for prefecture in to_list(observation.get("Pref")):
        for area in to_list(prefecture.get("Area")):
            for city in to_list(area.get("City")):
                intensity = city.get("MaxInt")
                regions.append({
                    "prefecture": prefecture.get("Name"),
                    "area": area.get("Name"),
                    "city": city.get("Name"),
                    "intensity": intensity,
                    "intensity_label": format_intensity(intensity),
                })

    return {
        "earthquake_detected": data.get("earthquake_detected", False) is True,
        "event_id": data.get("event_id", "earthquake-mock"),
        "origin_time": timezone.now() if data.get("earthquake_detected") is True else None,
        "hypocenter": data.get("hypocenter"),
        "max_intensity": maximum,
        "max_intensity_label": format_intensity(maximum),
        "regions": regions,
        "source": "モックデータ",
    }


class Earthquake_list_info:

    #クラスからインスタンス（実体）を生成したときに自動的に呼び出される
    def __init__(self, config):

        #引数データを設定
        self.config = config

        api = config["api"]
        self.base_url = api["base_url"].rstrip("/") + "/"
        self.timeout = api["timeout"]
        self.max_records = api["max_records"]
        self.request_interval = api["request_interval"]
        self.alert_min_intensity = config.get("alert_min_intensity", 4)

        #対象地域のリストの初期化
        self.regions ={}

        # 有効な対象地域を１つずつ登録
        for region in config["regions"]:
            # 有効な地域を登録
            if region.get("enabled", True):
                prefecture = region["prefecture"]
                city = region["city"]

                # 都道府県名と市区町村名をキーとして登録
                self.regions[(prefecture, city)] = region
    
    #引数で指定された対象地域を取得
    def get_region(self, location):
        #データ方であるか
        if isinstance(location, dict):
            return location

        if isinstance(location, str):#文字列
            for region in self.regions.values():#対象地域
                if region.get("id") == location:#地域ID
                    return region

        #要素が2つ存在する場合に、都道府県名と市町村名を使って地域情報を取得す
        if isinstance(location, (tuple, list)) and len(location) == 2:
            return self.regions.get(tuple(location))

        return None


    # 指定された１地域の震度の情報を抽出する
    def extract_region(self, detail, location):

        # jsonから震度の情報を取得、　取得情報の本文、震度情報、観測情報の順に取得
        observation = (detail.get("Body", {}).get("Intensity", {}).get("Observation", {}))

        # 都道府県の検索
        for pref in to_list(observation.get("Pref")):
            pref_name = pref.get("Name")
            # 市町村の検索
            for area in to_list(pref.get("Area")):
                # 市町村の検索
                for city in to_list(area.get("City")):
                    city_name = city.get("Name")

                    # 都道府県名と市町村名で照合
                    key = (pref_name, city_name)
                    # 対象地域の情報を取得
                    region = self.get_region(location)
                    if region is None:
                        return None
                    #検索中の地域と対象地域が一致する
                    if key != (region.get("prefecture"),region.get("city")):
                        continue

                    #震度観測地点の情報を取得 地点名、観測地点のコード、震度、震度のラベルを取得
                    stations = []
                    for station in to_list(city.get("IntensityStation")):
                        stations.append({
                            "name": station.get("Name"),
                            "code": station.get("Code"),
                            "intensity": station.get("Int"),
                            "intensity_label": format_intensity( station.get("Int"))
                        })

                    #取得結果を返す　ID,県名、地域名、市区町村名、市区町村コード、震度、震度ラベル、観測地点の情報
                    return {
                        "id": region["id"],
                        "prefecture": pref_name,
                        "area": area.get("Name"),
                        "city": city_name,
                        "city_code": city.get("Code"),
                        "intensity": city.get("MaxInt"),
                        "intensity_label": format_intensity(
                            city.get("MaxInt")
                        ),
                        "stations": stations
                    }
        #何も一致しないとき
        return None

    #指定地域の地震情報の取得
    def get_earthquake_data(self, earthquake, detail, location):
        #上の関数を実行して、指定地域の震度情報を得る
        matched_region = self.extract_region(detail, location)#関数呼び出し

        # 一致する地域がない
        if matched_region is None:
            return None

        # 地震イベントIDを取得
        event_id = earthquake.get("eid")
        maximum = earthquake.get("maxi") or matched_region.get("intensity")

        #地震情報を辞書形式にまとめる
        return {
            "event_id": event_id,
            "origin_time": earthquake.get("at"),
            "report_time": earthquake.get("rdt"),
            "hypocenter": earthquake.get("anm"),
            "magnitude": earthquake.get("mag"),
            "coordinate": earthquake.get("cod"),
            "max_intensity": maximum,
            "max_intensity_label": format_intensity(
                maximum
            ),
            "regions": [matched_region],
            "source": "気象庁"
        }

    #設定された対象地域ごとの地震情報
    def get_earthquake_data_list(self, earthquake, detail):
        #結果を格納するリストを初期化
        results = []
        # 対象地域を順番に取得
        for region in self.regions.values():#initのregionsを使用
            #地域ごとの、地震情報を作成
            earthquake_data = self.get_earthquake_data(earthquake, detail, region)
            #有効な結果を追加
            if earthquake_data is not None:
                results.append(earthquake_data)
        return results

#対象地域が４以上であることを確認する
    def is_alert_target(self, earthquake_data):
        return any(
            is_intensity_at_least(
                region.get("intensity"), self.alert_min_intensity
            )
            for region in earthquake_data.get("regions", [])
        )

    # 地震関係のjsonをwebから一括で取得する
    def get_json(self, filename):
        #気象庁のサーバーにアクセス
        try:
            with urlopen(self.base_url + filename, timeout=self.timeout) as response: return json.load(response)
        except (URLError, OSError, ValueError) as exc:
            raise EarthquakeFetchError("気象庁の地震情報を取得できませんでした。") from exc

    
    #地震の一覧を取得する
    def get_earthquake_list(self):

        earthquakes = self.get_json("list.json")#後でパスを変更する
        #データ形式の確認、指定された変数が特定のデータ型であるか
        if not isinstance(earthquakes, list) or any( not isinstance(eq, dict) for eq in earthquakes):
            raise EarthquakeFetchError("地震一覧の形式が正しくありません。")
        #新しい順に並べ替え
        return sorted(earthquakes,key=lambda eq: eq.get("rdt") or "",reverse=True)


    #地震情報を取得し、対象地域ごとの観測情報をまとめる。
    def search(self):

        #最終的な地震情報を格納する
        results = []
        if not self.regions:
            return results

        #地震一覧のリストの取得
        earthquakes = self.get_earthquake_list()

        #重複、取得件数
        #地震ID
        processed_events = set()
        #地震のjsonの管理
        processed_files = set()
        # 詳細の取得成功件数
        successful_details = 0
        # 取得失敗件数
        failed_details = 0

        #地震情報
        for eq in earthquakes[:self.max_records]:
            #地震ごとのID
            event_id = eq.get("eid")
            #地震のファイル名
            filename = eq.get("json")

            #iftが取り消しの処理
            if eq.get("ift") == "取消":
                if event_id:
                    processed_events.add(event_id)
                continue

            #不要データ重複データの処理
            if not filename:#ファイル名が存在しない
                continue
            if event_id and event_id in processed_events:#処理済みの地震
                continue
            if filename in processed_files:#すでに取得したファイル
                continue
            processed_files.add(filename)#ファイル名が処理済みとして登録

            #地震詳細の登録
            try:
                detail = self.get_json(filename)#上の関数呼び出し
                if not isinstance(detail, dict):
                    raise EarthquakeFetchError("地震詳細の形式が正しくありません。")
                successful_details += 1
            #通信エラー
            except EarthquakeFetchError:
                failed_details += 1
                logger.warning("地震詳細の取得に失敗: %s", filename, exc_info=True)
                continue

            #finally:
            #    time.sleep(self.request_interval)

            # 市町村単位の情報があるか確認
            observation = (detail.get("Body", {}).get("Intensity", {}).get("Observation", {}))

            has_city_data = any(area.get("City")for pref in to_list(observation.get("Pref"))for area in to_list(pref.get("Area")))

            if not has_city_data:
                continue

            # 同じ地震の古い情報を重複処理しない
            if event_id:
                processed_events.add(event_id)

            #対象地域の地震情報を取得
            data_list = self.get_earthquake_data_list(eq, detail)#関数呼び出し
            if data_list:
                # 一覧画面では同じ地震を1行にまとめる。
                earthquake_data = dict(data_list[0])
                earthquake_data["regions"] = [region
                    for data in data_list
                    for region in data["regions"]]
                results.append(earthquake_data)

        #詳細の確認
        if failed_details and not successful_details:
            raise EarthquakeFetchError("地震の詳細情報を取得できませんでした。")
        return results

    #震度４以上を返す
    def get_alert_info(self):
        return Alert_info(self).search()


#発報に必要な情報のみを取り出す
class Alert_info:
    # 	地震情報の検索や発報判定を行う
    def __init__(self, earthquake_list_info):
        self.earthquake_list_info = earthquake_list_info

    def create(self, earthquake_data):
        #発報対象であるか
        if not self.earthquake_list_info.is_alert_target(earthquake_data):
            return None

        return {
            "event_id": earthquake_data.get("event_id"),
            "origin_time": earthquake_data.get("origin_time"),
            "hypocenter": earthquake_data.get("hypocenter"),
            "max_intensity": earthquake_data.get("max_intensity"),
            "max_intensity_label": earthquake_data.get("max_intensity_label"),
            "regions": earthquake_data.get("regions", []),
            "source": earthquake_data.get("source", "気象庁"),
        }
    # 取得した複数の地震情報から発報対象となる地震だけを取り出
    def search(self):
        alerts = []
        for earthquake_data in self.earthquake_list_info.search():
            alert = self.create(earthquake_data)
            if (
                alert is not None
                and alert["origin_time"] is not None
                and not is_alert_registered(alert["origin_time"])
            ):
                alerts.append(alert)
        return alerts

##一覧についてこれを呼び出す
def main_use():
    if use_mock_data():
        earthquake = make_mock_earthquake(load_mock_data())
        return [earthquake] if earthquake["earthquake_detected"] else []

    #設定ファイルの読み込み
    config = load_config()
    #クラスの定義
    fetcher = Earthquake_list_info(config)
    # 地震情報を取得し、対象地域ごとの観測情報をまとめる。
    results = fetcher.search()
    #地震情報の一覧を返す
    return results


##発報に関してこれを呼び出す
#震度４以上を発報する
def get_alert_info():
    if use_mock_data():
        earthquake = make_mock_earthquake(load_mock_data())
        if (
            earthquake["earthquake_detected"]
            and earthquake["regions"]
            and is_intensity_at_least(earthquake["max_intensity"], 4)
            and earthquake["origin_time"] is not None
            and not is_alert_registered(earthquake["origin_time"])
        ):
            return [earthquake]
        return []

    fetcher = Earthquake_list_info(load_config())
    return fetcher.get_alert_info()



