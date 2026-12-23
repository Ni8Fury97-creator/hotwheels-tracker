import json
import os
from datetime import datetime, timezone, timedelta
import requests

PINCODE = "421204"
LAT = "19.1670"
LNG = "73.0850"
NTFY_TOPIC = "hw_ni8fury_99"
DROPS_FILE = "drops.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-IN,en;q=0.9"
}

def send_push(title, message):
    try:
        requests.post(
            f"https://ntfy.sh{NTFY_TOPIC}",
            data=message.encode("utf-8"),
            headers={"Title": title, "Priority": "high"},
            timeout=10
        )
    except Exception as e:
        print("Push failed:", e)

def fetch_bigbasket():
    items = []
    url = "https://bigbasket.com"
    bb_headers = {**HEADERS, "x-channel": "BB-WEB"}
    try:
        res = requests.get(url, headers=bb_headers, timeout=15)
        if res.status_code == 200:
            data = res.json()
            tabs = data.get("tabs", [])
            for tab in tabs:
                products = tab.get("product_info", {}).get("products", [])
                for p in products:
                    name = p.get("desc", "")
                    if "hot wheels" in name.lower():
                        price = p.get("pricing", {}).get("discount", {}).get("prim_price", {}).get("sp", "179")
                        items.append({
                            "id": f"bb_{p.get('id')}",
                            "name": name,
                            "store": "BigBasket",
                            "price": int(float(price)),
                            "inStock": True
                        })
        else:
            print("BigBasket status:", res.status_code)
    except Exception as e:
        print("BigBasket error:", e)
    return items

def fetch_instamart():
    items = []
    url = f"https://swiggy.com{LAT}&lng={LNG}&str=hot+wheels&submitAction=ENTER"
    im_headers = {
        **HEADERS,
        "Referer": "https://swiggy.com",
        "Origin": "https://swiggy.com"
    }
    try:
        res = requests.get(url, headers=im_headers, timeout=15)
        if res.status_code == 200:
            data = res.json()
            widgets = data.get("data", {}).get("widgets", [])
            for w in widgets:
                for prod in w.get("data", []):
                    variations = prod.get("variations", [])
                    for v in variations:
                        name = v.get("display_name") or prod.get("display_name", "")
                        in_stock = v.get("inventory", {}).get("in_stock", True)
                        price = v.get("price", {}).get("offer_price", 17900) / 100
                        if "hot wheels" in name.lower() and in_stock:
                            items.append({
                                "id": f"im_{v.get('id', name)}",
                                "name": name,
                                "store": "Instamart",
                                "price": int(price),
                                "inStock": True
                            })
        else:
            print("Instamart status:", res.status_code)
    except Exception as e:
        print("Instamart error:", e)
    return items

def main():
    old_data = {"items": []}
    if os.path.exists(DROPS_FILE):
        with open(DROPS_FILE, "r") as f:
            old_data = json.load(f)

    old_ids = {item["id"] for item in old_data.get("items", [])}

    live_items = []
    live_items.extend(fetch_bigbasket())
    live_items.extend(fetch_instamart())

    new_drops = []
    for item in live_items:
        is_new = item["id"] not in old_ids
        item["isNew"] = is_new
        if is_new:
            new_drops.append(item)

    ist = timezone(timedelta(hours=5, minutes=30))
    now_str = datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")

    output = {
        "updated_at": now_str,
        "pincode": PINCODE,
        "items": live_items
    }

    with open(DROPS_FILE, "w") as f:
        json.dump(output, f, indent=2)

    print(f"Found {len(live_items)} total items ({len(new_drops)} new).")

    for car in new_drops:
        send_push(
            f"New Hot Wheels ({PINCODE})!",
            f"{car['name']} live on {car['store']} for ₹{car['price']}"
        )

if __name__ == "__main__":
    main()
