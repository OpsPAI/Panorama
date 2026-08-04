from locust import HttpUser, TaskSet, task, constant
from locust import LoadTestShape

import random

class HotelReservationTaskSet(TaskSet):
    def __init__(self, parent):
        super().__init__(parent)
    
    def get_user(self):
        id = random.randint(0, 500)
        user_name = f"Cornell_{id}"
        pass_word = str(id) * 10
        return user_name, pass_word


    @task(120)
    def search_hotel(self):
        in_date = random.randint(9, 23)
        out_date = random.randint(in_date + 1, 24)
        in_date_str = f"2015-04-{in_date:02d}"
        out_date_str = f"2015-04-{out_date:02d}"
        lat = 38.0235 + (random.randint(0, 481) - 240.5) / 1000.0
        lon = -122.095 + (random.randint(0, 325) - 157.0) / 1000.0

        url = f"/hotels?inDate={in_date_str}&outDate={out_date_str}&lat={lat}&lon={lon}"
        headers = {
            # "Content-Type": "application/x-www-form-urlencoded"
        }
        self.client.get(url=url, headers=headers)
    
    @task(78)
    def recommend(self):
        coin = random.random()
        if coin < 0.33:
            req_param = "dis"
        elif coin < 0.66:
            req_param = "rate"
        else:
            req_param = "price"

        # 随机生成纬度和经度
        lat = 38.0235 + (random.randint(0, 481) - 240.5) / 1000.0
        lon = -122.095 + (random.randint(0, 325) - 157.0) / 1000.0

        url = f"/recommendations?require={req_param}&lat={lat}&lon={lon}"
        headers = {
            # "Content-Type": "application/x-www-form-urlencoded"
        }
        self.client.get(url=url, headers=headers)

    @task(1)
    def reserve(self):
        in_date = random.randint(9, 23)
        out_date = in_date + random.randint(1, 5)
        in_date_str = f"2015-04-{in_date:02d}"
        out_date_str = f"2015-04-{out_date:02d}"

        hotel_id = str(random.randint(1, 80))
        user_id, password = self.get_user()
        cust_name = user_id
        num_room = "1"


        # 随机生成纬度和经度
        lat = 38.0235 + (random.randint(0, 481) - 240.5) / 1000.0
        lon = -122.095 + (random.randint(0, 325) - 157.0) / 1000.0

        url = (f"/reservation?inDate={in_date_str}&outDate={out_date_str}&lat={lat}&lon={lon}"
            f"&hotelId={hotel_id}&customerName={cust_name}&username={user_id}&password={password}"
            f"&number={num_room}")
        headers = {
            # "Content-Type": "application/x-www-form-urlencoded"
        }
        self.client.post(url=url, headers=headers)
    
    @task(1)
    def user_login(self):
        user_id, password = self.get_user()

        url = f"/user?username={user_id}&password={password}"
        headers = {
            # "Content-Type": "application/x-www-form-urlencoded"
        }
        self.client.post(url=url, headers=headers)
    
class WebsiteUser(HttpUser):
    def on_start(self):
        return super().on_start()

    def on_stop(self):
        return super().on_stop()
    host = "http://localhost:31521/"
    wait_time = constant(1)
    tasks = [HotelReservationTaskSet]
    
class StagesShape(LoadTestShape):
    """
    A simply load test shape class that has different user and spawn_rate at
    different stages.

    Keyword arguments:

        stages -- A list of dicts, each representing a stage with the following keys:
            duration -- When this many seconds pass the test is advanced to the next stage
            users -- Total user count
            spawn_rate -- Number of users to start/stop per second
            stop -- A boolean that can stop that test at a specific stage

        stop_at_end -- Can be set to stop once all stages have run.
    """

    def __init__(self):
        super().__init__()
        lines = []
        with open("./workload_intensity_train.req", 'r') as f:
            lines = list(map(int, f.readlines()))
            lines = [x*2 for i,x in enumerate(lines) if i%1==0]
            self.lines = ([5]*5+[10]*5+lines+[1]*10)
    
    def tick(self):
        run_time = self.get_run_time()
        for i, v in enumerate(self.lines):
            if run_time < (i+1)*5:
                tick_data = (v, 100)                
                return tick_data

