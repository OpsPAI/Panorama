import random
import time
from datetime import datetime
import string

class TrainTicket_API:
    def __init__(self, simulator, dependencyMiner, Gateway=False):
        self.simulator = simulator
        self.dependencyMiner = dependencyMiner
        self.Gateway = Gateway

        self.headers = None
    
    def login(self):
        username="fdse_microservice"
        password="111111"
        data = '{"username":"' + username + '","password":"' + password + '"}'

        url = f"/api/v1/users/login"
        
        cookies = {
            'JSESSIONID': '9ED5635A2A892A4BA31E7E98533A279D',
            'YsbCaptcha': '025080CF8BA94594B09E283F17815444',
        }

        headers = {
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'X-Requested-With': 'XMLHttpRequest',
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36',
            'Content-Type': 'application/json',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }

        api = {
            'method': 'POST',
            'api': url,
            'headers': headers,
            'cookies': cookies,
            'data': data,
            'verify': False
        }


        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)
        
        token = res.json().get("data").get("token")
        print(token)
        self.headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }
        self.headers["Authorization"] = "Bearer " + token

    def query_admin_basic_config(self):
        url = f"/api/v1/adminbasicservice/adminbasic/configs"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        api = {
            'method': 'GET',
            'api': url,
            'headers': self.headers
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)
    
    def query_advanced_ticket(self):
        url = f"/api/v1/travelplanservice/travelPlan/quickest"

        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        payload = {
            "departureTime": time.strftime("%Y-%m-%d", time.localtime()),
            "startingPlace": "Shang Hai",
            "endPlace": "Su Zhou"
        }

        api = {
            'method': 'POST',
            'api': url,
            'headers': self.headers,
            'json': payload
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)
    
    #
    def query_assurances(self):
        url = f"/api/v1/assuranceservice/assurances/types"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        api = {
            'method': 'GET',
            'api': url,
            'headers': self.headers
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

    #
    def query_food(self):
        url = f"/api/v1/foodservice/foods/2021-07-14/Shang Hai/Su Zhou/D1345"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        api = {
            'method': 'GET',
            'api': url,
            'headers': self.headers
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

        return [{
            "foodName": "Soup",
            "foodPrice": 3.7,
            "foodType": 2,
            "stationName": "Su Zhou",
            "storeName": "Roman Holiday"
        }]

    #
    def query_contacts(self):
        url = f"/api/v1/contactservice/contacts/account/4d2a46c7-71cb-4cf1-b5bb-b68406d9da6f"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        api = {
            'method': 'GET',
            'api': url,
            'headers': self.headers
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

        data = res.json().get("data")
        ids = [d.get("id") for d in data if d.get("id") is not None]
        return ids

    def query_and_preserve(self, need_food, need_assurance, need_consign):
        # high speed
        url = f"/api/v1/travelservice/trips/left"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }
        payload = {
            "departureTime": datetime.now().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3],
            "startingPlace": "Shang Hai",
            "endPlace": "Su Zhou"
        }

        api = {
            'method': 'POST',
            'api': url,
            'headers': self.headers,
            'json': payload
        }
        
        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

        data = res.json().get("data")
        trip_ids = []
        for d in data:
            trip_id = d.get("tripId").get("type") + d.get("tripId").get("number")
            trip_ids.append(trip_id)

        self.query_assurances()
        food_result = self.query_food()
        contacts_result = self.query_contacts()

        base_preserve_payload = {
            "accountId": "4d2a46c7-71cb-4cf1-b5bb-b68406d9da6f",
            "assurance": "0",
            "contactsId": "",
            "date": time.strftime("%Y-%m-%d", time.localtime()),
            "from": "Shang Hai",
            "to": "Su Zhou",
            "tripId": ""
        }
        trip_id = random.choice(trip_ids)
        base_preserve_payload["tripId"] = trip_id
        
        if need_food:
            food_dict = random.choice(food_result)
            base_preserve_payload.update(food_dict)
        else:
            base_preserve_payload["foodType"] = "0"

        if need_assurance:
            base_preserve_payload["assurance"] = 1

        contacts_id = random.choice(contacts_result)
        base_preserve_payload["contactsId"] = contacts_id

        seat_type = random.choice(["2", "3"])
        base_preserve_payload["seatType"] = seat_type

        if need_consign:
            consign = {
                "consigneeName": ''.join(random.choices(string.ascii_letters, k=random.randint(4, 10))),
                "consigneePhone": ''.join(random.choices(string.digits, k=random.randint(8, 15))),
                "consigneeWeight": random.randint(1, 10),
                "handleDate": time.strftime("%Y-%m-%d", time.localtime())
            }
            base_preserve_payload.update(consign)

        preserve_url = f"/api/v1/preserveservice/preserve"
        preserve_api = {
            "method": "POST",
            "api": preserve_url,
            "headers": self.headers,
            "json": base_preserve_payload
        }
        print(preserve_api)

        res, allTraces = self.simulator.simulate(preserve_api)
        self.dependencyMiner.mine_sequential_dependency(preserve_url, allTraces, self.Gateway)

    def query_and_preserve_other(self, need_food, need_assurance, need_consign):
        # normal
        url = f"/api/v1/travel2service/trips/left"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }
        payload = {
            "departureTime": time.strftime("%Y-%m-%d", time.localtime()),
            "startingPlace": "Shang Hai",
            "endPlace": "Nan Jing"
        }

        api = {
            'method': 'POST',
            'api': url,
            'headers': self.headers,
            'json': payload
        }
        
        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

        data = res.json().get("data")
        trip_ids = []
        for d in data:
            trip_id = d.get("tripId").get("type") + d.get("tripId").get("number")
            trip_ids.append(trip_id)

        self.query_assurances()
        food_result = self.query_food()
        contacts_result = self.query_contacts()

        base_preserve_payload = {
            "accountId": "4d2a46c7-71cb-4cf1-b5bb-b68406d9da6f",
            "assurance": "0",
            "contactsId": "",
            "date": time.strftime("%Y-%m-%d", time.localtime()),
            "from": "Shang Hai",
            "to": "Nan Jing",
            "tripId": ""
        }
        trip_id = random.choice(trip_ids)
        base_preserve_payload["tripId"] = trip_id
        
        if need_food:
            food_dict = random.choice(food_result)
            base_preserve_payload.update(food_dict)
        else:
            base_preserve_payload["foodType"] = "0"

        if need_assurance:
            base_preserve_payload["assurance"] = 1

        contacts_id = random.choice(contacts_result)
        base_preserve_payload["contactsId"] = contacts_id

        seat_type = random.choice(["2", "3"])
        base_preserve_payload["seatType"] = seat_type

        if need_consign:
            consign = {
                "consigneeName": ''.join(random.choices(string.ascii_letters, k=random.randint(4, 10))),
                "consigneePhone": ''.join(random.choices(string.digits, k=random.randint(8, 15))),
                "consigneeWeight": random.randint(1, 10),
                "handleDate": time.strftime("%Y-%m-%d", time.localtime())
            }
            base_preserve_payload.update(consign)

        preserve_url = f"/api/v1/preserveotherservice/preserveOther"
        preserve_api = {
            "method": "POST",
            "api": preserve_url,
            "headers": self.headers,
            "json": base_preserve_payload
        }

        print(preserve_api)

        res, allTraces = self.simulator.simulate(preserve_api)
        self.dependencyMiner.mine_sequential_dependency(preserve_url, allTraces, self.Gateway)

    def query_admin_basic_price(self):
        url = f"/api/v1/adminbasicservice/adminbasic/prices"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }
        
        api = {
            "method": "GET",
            "api": url,
            "headers": self.headers
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

    #
    def query_orders(self, types, query_other=False):
        url = ""
        if query_other:
            url = f"/api/v1/orderOtherService/orderOther/refresh"
        else:
            url = f"/api/v1/orderservice/order/refresh"

        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }
        payload = {
            "loginId": "4d2a46c7-71cb-4cf1-b5bb-b68406d9da6f",
        }
        
        api = {
            "method": "POST",
            "headers": self.headers,
            "api": url,
            "json": payload
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

        data = res.json().get("data")
        pairs = []
        for d in data:
            # status = 0: not paid
            # status=1 paid not collect
            # status=2 collected
            if d.get("status") in types:
                order_id = d.get("id")
                trip_id = d.get("trainNumber")
                pairs.append((order_id, trip_id))
        return pairs

    #
    def cancel_one_order(self, order_id, uuid):
        url = f"/api/v1/cancelservice/cancel/{order_id}/{uuid}"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        api = {
            "method": "GET",
            "api": url,
            "headers": self.headers
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

    def query_and_cancel(self):
        pairs = self.query_orders(types=tuple([0]))
        pairs2 = self.query_orders(types=tuple([0]), query_other=True)

        if not pairs and not pairs2:
            return

        pairs = pairs + pairs2
        pair = random.choice(pairs)

        self.cancel_one_order(pair[0], "4d2a46c7-71cb-4cf1-b5bb-b68406d9da6f")

    #
    def collect_one_order(self, order_id):
        url = f"/api/v1/executeservice/execute/collected/{order_id}"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        api = {
            "method": "GET",
            "api": url,
            "headers": self.headers
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)
        
    def query_and_collect_ticket(self):
        pairs = self.query_orders(types=tuple([0]))
        pairs2 = self.query_orders(types=tuple([0]), query_other=True)

        if not pairs and not pairs2:
            return

        pairs = pairs + pairs2
        pair = random.choice(pairs)

        self.collect_one_order(pair[0])

    #
    def enter_station(self, order_id):
        url = f"/api/v1/executeservice/execute/execute/{order_id}"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        api = {
            "method": "GET",
            "api": url,
            "headers": self.headers
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

    def query_and_enter_station(self):
        pairs = self.query_orders(types=tuple([0]))
        pairs2 = self.query_orders(types=tuple([0]), query_other=True)

        if not pairs and not pairs2:
            return

        pairs = pairs + pairs2
        pair = random.choice(pairs)

        self.enter_station(pair[0])

    #
    def query_orders_all_info(self, query_other=False):
        if query_other:
            url = f"/api/v1/orderOtherService/orderOther/refresh"
        else:
            url = f"/api/v1/orderservice/order/refresh"

        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        payload = {
            "loginId": "4d2a46c7-71cb-4cf1-b5bb-b68406d9da6f",
        }

        api = {
            "method": "POST",
            "api": url,
            "headers": self.headers,
            "json": payload
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

        data = res.json().get("data")
        pairs = []
        for d in data:
            result = {}
            result["accountId"] = d.get("accountId")
            result["targetDate"] = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))
            result["orderId"] = d.get("id")
            result["from"] = d.get("from")
            result["to"] = d.get("to")
            pairs.append(result)

        return pairs


    #
    def query_one_and_put_consign(self, pairs):
        pair = random.choice(pairs)

        url = f"/api/v1/consignservice/consigns"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        consignload = {
            "accountId": pair["accountId"],
            "handleDate": time.strftime('%Y-%m-%d', time.localtime(time.time())),
            "targetDate": pair["targetDate"],
            "from": pair["from"],
            "to": pair["to"],
            "orderId": pair["orderId"],
            "consignee": "32",
            "phone": "12345677654",
            "weight": "32",
            "id": "",
            "isWithin": False
        }

        api = {
            "method": "PUT",
            "api": url,
            "headers": self.headers,
            "json": consignload
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

    def query_and_put_consign(self):
        pairs = self.query_orders_all_info()
        pairs2 = self.query_orders_all_info(query_other=True)
        pairs = pairs + pairs2
        self.query_one_and_put_consign(pairs)

    #
    def rebook_ticket(self, old_order_id, old_trip_id, new_trip_id, new_date, new_seat_type):
        url = f"/api/v1/rebookservice/rebook"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        payload = {
            "oldTripId": old_trip_id,
            "orderId": old_order_id,
            "tripId": new_trip_id,
            "date": new_date,
            "seatType": new_seat_type
        }

        api = {
            "method": "POST",
            "api": url,
            "headers": self.headers,
            "json": payload
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

    def query_and_rebook(self):
        pairs = self.query_orders(types=tuple([0]))
        pairs2 = self.query_orders(types=tuple([1]), query_other=True)

        if not pairs and not pairs2:
            return

        pairs = pairs + pairs2

        pair = random.choice(pairs)
        new_trip_id = "D1345"
        new_date = time.strftime("%Y-%m-%d", time.localtime())
        new_seat_type = "3"

        self.rebook_ticket(old_order_id=pair[0], old_trip_id=pair[1], new_trip_id=new_trip_id, new_date=new_date, new_seat_type=new_seat_type)
    
    #
    def pay_one_order(self, order_id, trip_id):
        url = f"/api/v1/inside_pay_service/inside_payment"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        payload = {
            "orderId": order_id,
            "tripId": trip_id
        }

        api = {
            "method": "POST",
            "api": url,
            "headers": self.headers,
            "json": payload
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)


    def query_order_and_pay(self):
        pairs = self.query_orders(types=tuple([0, 1]))
        pairs2 = self.query_orders(types=tuple([0, 1]), query_other=True)

        pairs = pairs + pairs2

        pair = random.choice(pairs)
        self.pay_one_order(pair[0], pair[1])

    def query_route(self):
        url = f"/api/v1/routeservice/routes/92708982-77af-4318-be25-57ccb0ff69ad"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        api = {
            "method": "GET",
            "api": url,
            "headers": self.headers
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)
        
    def query_travel_left_parallel(self):
        url = f"/api/v1/travelservice/trips/left_parallel"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }

        payload = {
            "departureTime": time.strftime("%Y-%m-%d", time.localtime()),
            "startingPlace": "Su Zhou",
            "endPlace": "Shang Hai"
        }

        api = {
            "method": "POST",
            "api": url,
            "headers": self.headers,
            "json": payload
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

    def query_travel_left(self):
        url = f"/api/v1/travel2service/trips/left"
        headers = {
            "Cookie": "JSESSIONID=823B2652E3F5B64A1C94C924A05D80AF; YsbCaptcha=2E037F4AB09D49FA9EE3BE4E737EAFD2",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmZHNlX21pY3Jvc2VydmljZSIsInJvbGVzIjpbIlJPTEVfVVNFUiJdLCJpZCI6IjRkMmE0NmM3LTcxY2ItNGNmMS1iNWJiLWI2ODQwNmQ5ZGE2ZiIsImlhdCI6MTYyNzE5OTA0NCwiZXhwIjoxNjI3MjAyNjQ0fQ.3IIwwz7AwqHtOFDeXfih25i6_7nQBPL_K7BFxuyFiKQ",
            "Content-Type": "application/json"
        }
        payload = {
            "departureTime": datetime.now().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3],
            "startingPlace": "Shang Hai",
            "endPlace": "Nan Jing"
        }

        api = {
            "method": "POST",
            "api": url,
            "headers": self.headers,
            "json": payload
        }

        res, allTraces = self.simulator.simulate(api)
        self.dependencyMiner.mine_sequential_dependency(url, allTraces, self.Gateway)

    def run(self):
        self.login()
        self.query_admin_basic_config()
        self.query_advanced_ticket()

        self.query_and_preserve(True, True, True)
        self.query_and_preserve(False, True, True)
        self.query_and_preserve(True, False, True)
        self.query_and_preserve(True, True, False)
        self.query_and_preserve(True, False, False)
        self.query_and_preserve(False, True, False)
        self.query_and_preserve(False, False, True)
        self.query_and_preserve(False, False, False)

        self.query_and_preserve_other(True, True, True)
        self.query_and_preserve_other(False, True, True)
        self.query_and_preserve_other(True, False, True)
        self.query_and_preserve_other(True, True, False)
        self.query_and_preserve_other(True, False, False)
        self.query_and_preserve_other(False, True, False)
        self.query_and_preserve_other(False, False, True)
        self.query_and_preserve_other(False, False, False)

        self.query_admin_basic_price()
        self.query_and_cancel()
        self.query_and_collect_ticket()
        self.query_and_enter_station()
        self.query_and_put_consign()
        self.query_and_rebook()
        self.query_order_and_pay()
        self.query_route()
        self.query_travel_left_parallel()
        self.query_travel_left()
        
        result = self.dependencyMiner.result()
        return result
        
        