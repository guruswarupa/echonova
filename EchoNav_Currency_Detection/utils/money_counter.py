class MoneyCounter:

    def __init__(self):

        self.notes = []


    def add_note(self, value):

        if value not in self.notes:

            self.notes.append(value)

            return True


        return False


    def get_total(self):

        return sum(self.notes)


    def reset(self):

        self.notes.clear()