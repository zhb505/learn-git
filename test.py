import threading
from ipaddress import v4_int_to_packed
from symtable import Class


# class Person:
#     def __init__(self, name, age):
#         self.name = name
#         self.age = age
#     def speak(self):
#         print("Hello " + self.name,f"今年{self.age}岁了")
# class Student(Person):
#       #def __init__(self, name, age, marks):
#       #  super().__init__(name, age)
#       #  self.marks = marks
#       pass
# t1 = Student("bingbing",18)
# t1.speak()

# class Animal:
#     def eat(self):
#         print('Animal is eating')
# class Dog(Animal):
#     def eat(self):
#         super().eat()
#         print('Dog is eating')
# class Cat(Animal):
#     def eat(self):
#         print('Cat is eating')
# def test(obj):
#     obj.eat()
#
# animal = Animal()
# dog = Dog()
# cat = Cat()
# #test(animal)
# test(dog)
# #test(cat)
#
# class Person():
#     name = "bing"
#     def __init__(self, sex, age):
#         self.sex = sex
#         self.age = age
# class Boy(Person):
#     print(f"内部调用{Person.name}")
# boy = Boy("男",18)
# @staticmethod
# class Girl(Person):
# #     def introduce():
# #         print(Person.name)
# # girl = Girl("nv",12)
#
#
# import os
# import platform
# def ping_host(ip):
#     """执行ping命令，返回是否通"""
#     # 根据系统选择ping参数
#     param = "-n 1" if platform.system().lower() == "windows" else "-c 1"
#     # 执行ping命令，静默输出
#     ret = os.system(f"ping {param} -w 500 {ip} > nul 2>&1")
#     return ret == 0
#
# def scan_network():
#     # 网段范围：172.16.0.1 至 172.16.5.255
#     print("开始扫描网段 172.16.0.1 ~ 172.16.0.214，仅输出无法连通的IP...\n")
#     block_ips = {"172.16.0.158", "172.16.0.159", "172.16.0.160", "172.16.0.161",
#                  "172.16.0.162", "172.16.0.163", "172.16.0.164", "172.16.0.165",
#                  "172.16.0.166","172.16.0.168", "172.16.0.169", "172.16.0.170",
#                  "172.16.0.171", "172.16.0.171", "172.16.0.172", "172.16.0.173",
#                  "172.16.0.16", "172.16.0.76", "172.16.0.130","172.16.0.138",
#                  "172.16.0.145", "172.16.0.147"}
#
#     # 172.16.0 段
#     for frist in range(1, 214):
#         ip = f"172.16.0.{frist}"
#         if ip in block_ips:
#             #print(f"跳过屏蔽IP:{ip}")
#             continue
#         if not ping_host(ip):
#             print(f"无法连通: {ip}")
#     print("\n扫描完成！")
#
# if __name__ == "__main__":
#     scan_network()


# from collections.abc import Iterable
# a = {1,2,3,4,5,6,7,8,9,10}
# print(isinstance(a, Iterable))
# # a1 = iter(a)
# a1 = a.__iter__()
# print(next(a1))
# print(next(a1))
# print(next(a1))
# print(a1.__next__())


# import os
# import threading
# from threading import Thread,Lock
# li = []
# def write():
#     for i in range(10):
#         li.append(i)
#     print("数据存储",li)
# def read():
#     print("读取数据：",li)
# if __name__ == "__main__":
#     t1 = threading.Thread(target=write)
#     t2 = threading.Thread(target=read)
#     t1.start()
#     print("线程名：",threading.current_thread().name,os.getppid())
#    # print(os.getpid())
#     t1.join()
#     t2.start()
#     print("线程名：", threading.current_thread().name, os.getppid())
#     t2.join()

import time,os
from multiprocessing import Process , Queue

from pydantic.deprecated.class_validators import V1Validator

li = ["张三","李四","王五","赵六"]
def wdata(q1):
    for x in li:
        q1.put(x)
        print(f"数据存入：{x}")
        time.sleep(2)
def rdata(q2):
    while True:
        if q2.empty():
            break
        else:
            print("数据取出:",q2.get())
if __name__ == "__main__":
    q = Queue()
    p1 = Process(target=wdata,args=(q,))
    p2 = Process(target=rdata,args=(q,))
    p1.start()
    p1.join()
    p2.start()

    p2.join()ssss
22222go
ggg
xiaoming V1
xiaoming v3
xiaoming v4

biandong2


test V5
111
