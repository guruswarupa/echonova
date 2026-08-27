CURRENCY_VALUES = {

    "10": 10,
    "20": 20,
    "50": 50,
    "100": 100,
    "200": 200,
    "500": 500,
    "2000": 2000

}


def get_currency_value(class_name):

    if class_name in CURRENCY_VALUES:
        return CURRENCY_VALUES[class_name]

    return None