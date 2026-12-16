# JSON形式のデータの読み込み・変換・保存
import json
import time
import sys
import requests

from pathlib import Path
from earth import EarthquakeMonitor, to_list

#対象地域のパス
CONFIG_PATH = Path(__file__).resolve().parent / "place.json"


INTENSITY_MAP = {
    "5-": "5弱",
    "5+": "5強",
    "6-": "6弱",
    "6+": "6強",
}

class EarthquakeMonitor:

    #クラスからインスタンス（実体）を生成したときに自動的に呼び出される
    def __init__(self, config):

        #引数データを設定
        self.config = config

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
                    region = self._get_region(location)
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
        matched_region = self.extract_region(detail, location)

        # 一致する地域がない
        if matched_region is None:
            return None

        # 地震イベントIDを取得
        event_id = earthquake.get("eid")

        #地震情報を辞書形式にまとめる
        return {
            "event_id": event_id,
            "origin_time": earthquake.get("at"),
            "report_time": earthquake.get("rdt"),
            "hypocenter": earthquake.get("anm"),
            "magnitude": earthquake.get("mag"),
            "coordinate": earthquake.get("cod"),
            "max_intensity": earthquake.get("maxi"),
            "max_intensity_label": format_intensity(
                earthquake.get("maxi")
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




