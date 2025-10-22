class Node():
    def __init__(self, data, next):
        self.__data=data
        self.__next=next

    @property
    def data(self):
        return self.__data

    @data.setter
    def data(self,data):
        self.__data=data

    @property
    def next(self):
        return self.__next

    @next.setter
    def next(self,next_node):
        self.__next=next_node

    def __str__(self):
        return str(self.data)+' '+str(self.next)

   

