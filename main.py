from api.langgraph import run



if __name__ == "__main__":
    a = input("Enter the topic: ")
    b = input("Enter the method (cornell/outline/charting): ")
    run(a, b)
