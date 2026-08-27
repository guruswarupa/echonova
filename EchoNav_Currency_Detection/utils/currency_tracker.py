import time


class CurrencyTracker:

    def __init__(self):

        self.last_currency = None
        self.last_time = 0

        self.reset_time = 5


    def is_new_currency(self, currency):

        current_time = time.time()


        # first detection
        if self.last_currency is None:

            self.last_currency = currency
            self.last_time = current_time

            return True


        # same note
        if currency == self.last_currency:

            self.last_time = current_time

            return False


        # different note
        self.last_currency = currency
        self.last_time = current_time

        return True