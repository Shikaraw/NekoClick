import pyautogui as pg
import time
import config


def click(x, y):
    pg.click(x=x, y=y)


def doubleClick(x, y):
    pg.doubleClick(x=x, y=y)


def rightClick(x, y):
    pg.rightClick(x=x, y=y)


def move(x, y):
    pg.moveTo(x=x, y=y, duration=config.move_time)


def pressdown(x, y):
    pg.mouseDown(x=x, y=y)


def release():
    pg.mouseUp()


def delay(t):
    time.sleep(t)
