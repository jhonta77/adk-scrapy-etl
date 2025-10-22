from NodeClass import Node


class List():
    def __init__(self, head, tail, size):
        self.__head=head
        self.__tail=tail
        self.__size=size

    @property
    def head(self):
        return self.__head

    @head.setter
    def head(self,head):
        self.__head=head

    @property
    def tail(self):
        return self.__tail

    @tail.setter
    def tail(self,tail):
        self.__tail=tail

    @property
    def size(self):
        return self.__size

    @size.setter
    def size(self,size):
        self.__size=size

    def size(self):
        return self.__size

    def isempty(self):
        if self.__size==0:
            return True
        else:
            return False

    def setsize(self,size):
        self.__size=size

    def first(self):
        return self.__head

    def last(self):
        return self.__tail
    
    def addfirst(self,data):
        if self.isempty():
            self.__size = 1
            self.__head = Node(data, None)
            self.__tail = self.__head
        else:
            self.__size += 1
            self.__head = Node(data, self.__head)

    def addlast(self,data):
        if self.isempty():
            self.__size = 1
            self.__head = Node(data, None)
            self.__tail = self.__head
        else:
            self.__size += 1
            self.__tail.next = Node(data, None)
            self.__tail = self.__tail.next
    
    def remove_first(self):
        if self.isempty():
            return None
        removed_node = self.__head
        self.__head = removed_node.next
        self.__size -= 1
        if self.__head is None:
            self.__tail = None
        removed_node.next = None
        return removed_node.data

    def remove_last(self):
        if self.isempty():
            return None
        if self.__size == 1:
            data = self.__head.data
            self.__head = None
            self.__tail = None
            self.__size = 0
            return data
        current = self.__head
        while current.next is not self.__tail:
            current = current.next
        removed_node = self.__tail
        current.next = None
        self.__tail = current
        self.__size -= 1
        return removed_node.data

    def removefirst(self):
        return self.remove_first()

    def removelast(self):
        return self.remove_last()

    def __str__(self):
        return str(self.head)+' '+str(self.tail)+' '+str(self.size)

