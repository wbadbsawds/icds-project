#!/usr/bin/env python3
# -*- coding: utf-8 -*-


# import all the required  modules
import threading
import select
from tkinter import *
from tkinter import font
from tkinter import ttk
from chat_utils import *
from client_state_machine import _detect_emotion
import json


# GUI class for the chat
class GUI:
    # constructor method
    def __init__(self, send, recv, sm, s):
        # chat window which is currently hidden
        self.Window = Tk()
        self.Window.withdraw()
        self.send = send
        self.recv = recv
        self.sm = sm
        self.socket = s
        self.my_msg = ""
        self.system_msg = ""
        self.photo_refs = []

    def login(self):
        # login window
        self.login = Toplevel()
        # set the title
        self.login.title("Login")
        self.login.resizable(width = False, 
                             height = False)
        self.login.configure(width = 400,
                             height = 300)
        # create a Label
        self.pls = Label(self.login, 
                       text = "Please login to continue",
                       justify = CENTER, 
                       font = "Helvetica 14 bold")
          
        self.pls.place(relheight = 0.15,
                       relx = 0.2, 
                       rely = 0.07)
        # create a Label
        self.labelName = Label(self.login,
                               text = "Name: ",
                               font = "Helvetica 12")
          
        self.labelName.place(relheight = 0.2,
                             relx = 0.1, 
                             rely = 0.2)
          
        # create a entry box for 
        # tyoing the message
        self.entryName = Entry(self.login, 
                             font = "Helvetica 14")
          
        self.entryName.place(relwidth = 0.4, 
                             relheight = 0.12,
                             relx = 0.35,
                             rely = 0.2)
          
        # set the focus of the curser
        self.entryName.focus()
          
        # create a Continue Button 
        # along with action
        self.go = Button(self.login,
                         text = "CONTINUE", 
                         font = "Helvetica 14 bold", 
                         command = lambda: self.goAhead(self.entryName.get()))
          
        self.go.place(relx = 0.4,
                      rely = 0.55)
        self.Window.mainloop()
  
    def goAhead(self, name):
        if len(name) > 0:
            msg = json.dumps({"action":"login", "name": name})
            self.send(msg)
            response = json.loads(self.recv())
            if response["status"] == 'ok':
                self.login.destroy()
                self.sm.set_state(S_LOGGEDIN)
                self.sm.set_myname(name)
                self.layout(name)
                self.textCons.config(state = NORMAL)
                # self.textCons.insert(END, "hello" +"\n\n")   
                self.textCons.insert(END, menu +"\n\n")      
                self.textCons.config(state = DISABLED)
                self.textCons.see(END)
                # while True:
                #     self.proc()
        # the thread to receive messages
            process = threading.Thread(target=self.proc)
            process.daemon = True
            process.start()
  
    # The main layout of the chat
    def layout(self,name):
        # Get screen width and height
        
        self.name = name
        # to show chat window
        self.Window.deiconify()
        self.Window.title("CHATROOM")
        self.Window.resizable(width = False,
                              height = False)
        self.Window.configure(width = 470,
                              height = 550,
                              bg = "#17202A")
        self.labelHead = Label(self.Window,
                             bg = "#17202A", 
                              fg = "#EAECEE",
                              text = self.name ,
                               font = "Helvetica 13 bold",
                               pady = 5)
          
        self.labelHead.place(relwidth = 1)
        self.line = Label(self.Window,
                          width = 450,
                          bg = "#ABB2B9")
          
        self.line.place(relwidth = 1,
                        rely = 0.07,
                        relheight = 0.012)
          
        self.textCons = Text(self.Window,
                             width = 20, 
                             height = 2,
                             bg = "#17202A",
                             fg = "#EAECEE",
                             font = "Helvetica 14", 
                             padx = 5,
                             pady = 5)
          
        self.textCons.place(relheight = 0.745,
                            relwidth = 1, 
                            rely = 0.08)
          
        self.labelBottom = Label(self.Window,
                                 bg = "#ABB2B9",
                                 height = 80)
          
        self.labelBottom.place(relwidth = 1,
                               rely = 0.825)
          
        self.entryMsg = Entry(self.labelBottom,
                              bg = "#2C3E50",
                              fg = "#EAECEE",
                              font = "Helvetica 13")
          
        # place the given widget
        # into the gui window
        
        
        self.entryMsg.place(relwidth=0.50, relheight=0.03, rely=0.03, relx=0.011)
        self.entryMsg.focus()

        self.buttonBot = Button(self.labelBottom,
                                text="🤖",
                                font="Helvetica 10 bold",
                                width=4,
                                bg="#ABB2B9",
                                command=lambda: self.chatWithBot())
        self.buttonBot.place(relx=0.525, rely=0.008, relheight=0.06, relwidth=0.07)

        # create a Send Button
        self.buttonMsg = Button(self.labelBottom,
                                text = "Send",
                                font = "Helvetica 10 bold", 
                                width = 20,
                                bg = "#ABB2B9",
                                command = lambda : self.sendButton(self.entryMsg.get()))
          
        self.buttonMsg.place(relx = 0.77,
                             rely = 0.008,
                             relheight = 0.06, 
                             relwidth = 0.22)
        
        
        
        self.buttonEmoji1 = Button(self.labelBottom,
                                text = "😀",
                                font = "Helvetica 10 bold", 
                                width = 4,
                                bg = "#ABB2B9",
                                command = lambda : self.sendEmoji("😀"))
        self.buttonEmoji1.place(relx=0.62, rely=0.008, relheight=0.06, relwidth=0.07)
        
        self.buttonEmoji2 = Button(self.labelBottom, 
                                   text="🔥", 
                                   font="Helvetica 10 bold",
                                   bg="#ABB2B9", 
                                   width = 4,
                                   anchor=CENTER, 
                                   padx=0, 
                                   pady=0,
                                   command=lambda: self.sendEmoji("🔥"))
        self.buttonEmoji2.place(relx=0.67, rely=0.008, relheight=0.06, relwidth=0.07)

        self.buttonEmoji3 = Button(self.labelBottom, 
                                   text="👍", 
                                   font="Helvetica 10 bold",
                                   bg="#ABB2B9", 
                                   width = 4,
                                   command=lambda: self.sendEmoji("👍"))
        self.buttonEmoji3.place(relx=0.735, rely=0.008, relheight=0.06, relwidth=0.07)
        
        self.textCons.config(cursor = "arrow")
          
        # create a scroll bar
        scrollbar = Scrollbar(self.textCons)
          
        # place the scroll bar 
        # into the gui window
        scrollbar.place(relheight = 1,
                        relx = 0.974)
          
        scrollbar.config(command = self.textCons.yview)
          
        self.textCons.config(state = DISABLED)
  
    # function to basically start the thread for sending messages
    def sendButton(self, msg):
        self.textCons.config(state = DISABLED)
        self.my_msg = msg
        # print(msg)
        self.entryMsg.delete(0, END)
        
    def sendEmoji(self, text):
        self.entryMsg.insert(END, text)
        self.entryMsg.focus()

    def chatWithBot(self):
        if self.sm.get_state() == S_CHATTING:
            if self.sm.peer == BOT_NAME:
                self.my_msg = "bye"
            else:
                self.entryMsg.delete(0, END)
                self.entryMsg.insert(0, "@chatbot ")
                self.entryMsg.focus()
        else:
            self.my_msg = "c " + BOT_NAME

    def proc(self):
        while True:
            read, _, _ = select.select([self.socket], [], [], 0)
            peer_msg = []
            if self.socket in read:
                peer_msg = self.recv()
            if len(self.my_msg) > 0 or len(peer_msg) > 0:
                new_output = self.sm.proc(self.my_msg, peer_msg)
                self.my_msg = ""
                # Pull out image URLs before accumulating into system_msg
                clean_lines = []
                for line in new_output.split('\n'):
                    if line.startswith('__IMAGE__:'):
                        self.textCons.config(state=NORMAL)
                        self.textCons.insert(END, "🖼️ generating image...\n\n")
                        self.textCons.config(state=DISABLED)
                        self.textCons.see(END)
                        threading.Thread(
                            target=self._fetch_and_insert_image,
                            args=(line[10:],),
                            daemon=True
                        ).start()
                    elif line.startswith('__EMOTION__:'):
                        text = line[12:]
                        self.textCons.config(state=NORMAL)
                        self.textCons.insert(END, "🤔 detecting emotion...\n\n")
                        self.textCons.config(state=DISABLED)
                        self.textCons.see(END)
                        threading.Thread(
                            target=self._detect_and_insert_emotion,
                            args=(text,),
                            daemon=True
                        ).start()
                    elif line.startswith('__EMOTION_CHAT__:'):
                        text = line[17:]
                        threading.Thread(
                            target=self._detect_and_send_emotion,
                            args=(text,),
                            daemon=True
                        ).start()
                    else:
                        clean_lines.append(line)
                self.system_msg = '\n'.join(clean_lines)
                self.textCons.config(state=NORMAL)
                self.textCons.insert(END, self.system_msg + "\n\n")
                self.textCons.config(state=DISABLED)
                self.textCons.see(END)
                self.system_msg = ""

    def _fetch_and_insert_image(self, url):
        try:
            import urllib.request as _urllib
            from PIL import Image
            import io
            ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            req = _urllib.Request(url, headers={"User-Agent": ua})
            with _urllib.urlopen(req, timeout=120) as resp:
                data = resp.read()
            if not data:
                raise ValueError("Empty response from image server")
            img = Image.open(io.BytesIO(data))
            img.thumbnail((300, 300))
            img = img.copy()
            def insert(img=img):
                from PIL import ImageTk as _itk
                photo = _itk.PhotoImage(img)
                self.photo_refs.append(photo)
                self.textCons.config(state=NORMAL)
                self.textCons.image_create(END, image=photo)
                self.textCons.insert(END, '\n\n')
                self.textCons.config(state=DISABLED)
                self.textCons.see(END)
            self.Window.after(0, insert)
        except Exception as e:
            err = str(e)
            def insert_fallback():
                self.textCons.config(state=NORMAL)
                self.textCons.insert(END, f'[Image error: {err}]\n')
                self.textCons.config(state=DISABLED)
            self.Window.after(0, insert_fallback)
                

    def _detect_and_insert_emotion(self, text):
        try:
            emotion = _detect_emotion(text)
            result = f"Emotion: {emotion}\n\n"
        except Exception as e:
            result = f"Emotion error: {e}\n\n"
        def insert():
            self.textCons.config(state=NORMAL)
            self.textCons.insert(END, result)
            self.textCons.config(state=DISABLED)
            self.textCons.see(END)
        self.Window.after(0, insert)

    def _detect_and_send_emotion(self, text):
        try:
            emotion = _detect_emotion(text)
            result = f"Emotion of \"{text}\": {emotion}"
        except Exception as e:
            result = f"Emotion error: {e}"
        mysend(self.sm.s, json.dumps(
            {"action": "exchange", "from": "[" + self.sm.me + "]", "message": result}))
        def insert():
            self.textCons.config(state=NORMAL)
            self.textCons.insert(END, f"[{self.sm.me}](me): {result}\n\n")
            self.textCons.config(state=DISABLED)
            self.textCons.see(END)
        self.Window.after(0, insert)

    def run(self):
        self.login()
# create a GUI class object
if __name__ == "__main__": 
    g = GUI()