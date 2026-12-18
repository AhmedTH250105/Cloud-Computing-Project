import time

def hello_world():
    start_time = time.perf_counter()

    message = "Hello World from our Serverless Function!"

    end_time = time.perf_counter()

    execution_time = (end_time - start_time) * 1000

    print(message)
    print(f"Execution Time: {execution_time:.6f} ms")


if __name__ == "__main__":
    hello_world()