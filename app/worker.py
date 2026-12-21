from app import analyze
from runs import Store, serve

if __name__ == "__main__":
    serve(Store(), analyze)
