import customtkinter as ctk

app = ctk.CTk()
app.title("나의 현대적인 앱")
app.geometry("400x240")

# 2. 버튼 클릭 시 실행될 함수
def button_callback():
    print("버튼이 클릭되었습니다!")

# 3. 버튼 위젯 추가
button = ctk.CTkButton(app, text="클릭하세요", command=button_callback)
button.pack(padx=20, pady=20)

# 4. 앱 실행
app.mainloop()