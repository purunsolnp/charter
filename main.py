import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, simpledialog
import openai
import os
import sys
from pathlib import Path
import pyperclip

def clean_proxy_environment():
    """프록시 관련 환경 변수를 완전히 정리"""
    proxy_vars = [
        'HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy',
        'FTP_PROXY', 'ftp_proxy', 'NO_PROXY', 'no_proxy',
        'ALL_PROXY', 'all_proxy'
    ]
    
    for var in proxy_vars:
        os.environ.pop(var, None)
    
    # 추가로 소문자/대문자 변형들도 제거
    for key in list(os.environ.keys()):
        if 'proxy' in key.lower():
            del os.environ[key]

class MedicalChartApp:
    def __init__(self, root):
        self.root = root
        self.root.title("차트 정리 프로그램")
        self.root.geometry("900x700")
        
        # 프록시 환경 변수 정리
        clean_proxy_environment()
        
        # 프롬프트 옵션 초기화
        self.prompt_options = {
            'show_unmentioned': True,  # 언급되지 않은 항목 표시 여부
            'unmentioned_text': '언급없음'  # 언급되지 않은 항목 표시 텍스트
        }
        
        # ttk 스타일 설정 (파란색 영역 제거)
        self.setup_ttk_style()
        
        # 메뉴바 생성
        self.create_menu()
        
        # OpenAI API 키 로드
        self.load_openai_key()
        
        # 노트북(탭) 생성
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # 초진 정리 탭
        self.create_first_visit_tab()
        
        # 재진 정리 탭
        self.create_follow_up_tab()
        
        # 재진 정리2 탭 (이전 진료와 현재 진료 비교)
        self.create_follow_up_comparison_tab()
    
    def setup_ttk_style(self):
        """ttk 스타일 설정 - 파란색 영역 제거"""
        try:
            style = ttk.Style()
            # Windows 기본 테마 사용
            style.theme_use('vista')
            
            # Frame과 LabelFrame의 배경색을 흰색으로 설정
            style.configure('TFrame', background='white')
            style.configure('TLabelframe', background='white')
            style.configure('TLabelframe.Label', background='white', foreground='black')
            
            # Notebook 탭의 배경색 설정
            style.configure('TNotebook', background='white')
            style.configure('TNotebook.Tab', background='white', foreground='black')
            
            # Button의 배경색 설정
            style.configure('TButton', background='white', foreground='black')
            
            # Scale의 배경색 설정
            style.configure('Horizontal.TScale', background='white')
            style.configure('Vertical.TScale', background='white')
            
        except Exception as e:
            print(f"스타일 설정 중 오류 발생: {e}")
    
    def load_openai_key(self):
        """OpenAI API 키를 config/openai_key.txt에서 로드"""
        try:
            key_path = Path("config/openai_key.txt")
            if key_path.exists():
                with open(key_path, 'r', encoding='utf-8') as f:
                    api_key = f.read().strip()
                if api_key and api_key != "your_openai_api_key_here":
                    try:
                        # 프록시 환경 변수 다시 한번 정리
                        clean_proxy_environment()
                        
                        # OpenAI 클라이언트 생성 (최신 버전 호환)
                        self.openai_client = openai.OpenAI(api_key=api_key)
                        
                        # API 키 테스트 (간단한 요청으로 연결 확인)
                        test_response = self.openai_client.models.list()
                        print("OpenAI API 연결 성공!")
                        
                    except Exception as e:
                        error_msg = str(e).lower()
                        if 'proxy' in error_msg or 'tunnel' in error_msg:
                            # 프록시 관련 오류인 경우 추가적인 환경 설정 시도
                            try:
                                # requests 세션 설정 변경
                                import requests
                                session = requests.Session()
                                session.trust_env = False  # 환경 변수 프록시 설정 무시
                                
                                # httpx를 사용하는 경우를 위한 설정
                                try:
                                    import httpx
                                    # 프록시 없이 HTTP 클라이언트 생성
                                    custom_client = httpx.Client(trust_env=False)
                                    self.openai_client = openai.OpenAI(
                                        api_key=api_key,
                                        http_client=custom_client
                                    )
                                except ImportError:
                                    # httpx가 없는 경우 기본 방법 사용
                                    self.openai_client = openai.OpenAI(api_key=api_key)
                                except Exception:
                                    # 그것도 안되면 기본 방법으로
                                    self.openai_client = openai.OpenAI(api_key=api_key)
                                
                                # 다시 테스트
                                test_response = self.openai_client.models.list()
                                print("프록시 우회 성공!")
                                
                            except Exception as e2:
                                messagebox.showerror("프록시 오류", 
                                    f"프록시 설정으로 인한 연결 오류가 발생했습니다.\n\n"
                                    f"오류 내용: {str(e2)}\n\n"
                                    f"해결 방법:\n"
                                    f"1. 회사/학교 네트워크라면 관리자에게 문의\n"
                                    f"2. VPN을 사용 중이라면 잠시 끄고 시도\n"
                                    f"3. 방화벽에서 Python/이 프로그램을 허용\n"
                                    f"4. 인터넷 연결 확인")
                                self.openai_client = None
                        else:
                            messagebox.showerror("API 오류", f"OpenAI API 연결 실패: {str(e)}")
                            self.openai_client = None
                else:
                    messagebox.showerror("오류", "OpenAI API 키를 config/openai_key.txt에 설정해주세요.")
                    self.openai_client = None
            else:
                # config 디렉토리와 파일이 없으면 생성
                config_dir = Path("config")
                config_dir.mkdir(exist_ok=True)
                key_path.touch()
                with open(key_path, 'w', encoding='utf-8') as f:
                    f.write("your_openai_api_key_here")
                messagebox.showinfo("안내", 
                    "config/openai_key.txt 파일이 생성되었습니다.\n"
                    "'설정 > OpenAI API 키 입력'에서 API 키를 설정해주세요.")
                self.openai_client = None
        except Exception as e:
            messagebox.showerror("오류", f"API 키 로드 중 오류가 발생했습니다: {str(e)}")
            self.openai_client = None
    
    def create_menu(self):
        """메뉴바 생성"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # 설정 메뉴
        settings_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="설정", menu=settings_menu)
        settings_menu.add_command(label="OpenAI API 키 입력", command=self.show_api_key_dialog)
        settings_menu.add_separator()
        settings_menu.add_command(label="API 키 확인", command=self.check_api_key)
        settings_menu.add_command(label="연결 테스트", command=self.test_connection)
        settings_menu.add_separator()
        settings_menu.add_command(label="프롬프트 옵션", command=self.show_prompt_options)
        settings_menu.add_separator()
        settings_menu.add_command(label="도움말", command=self.show_help)
        settings_menu.add_separator()
        settings_menu.add_command(label="프록시 문제 해결", command=self.show_proxy_help)
    
    def show_api_key_dialog(self):
        """API 키 입력 다이얼로그 표시"""
        api_key = simpledialog.askstring(
            "OpenAI API 키 입력", 
            "OpenAI API 키를 입력하세요:\n\n(API 키는 안전하게 저장됩니다)",
            show='*'
        )
        
        if api_key:
            if api_key.strip():
                self.save_api_key(api_key.strip())
                messagebox.showinfo("성공", "OpenAI API 키가 성공적으로 저장되었습니다.")
                # API 키 다시 로드
                self.load_openai_key()
            else:
                messagebox.showerror("오류", "API 키를 입력해주세요.")
    
    def save_api_key(self, api_key):
        """API 키를 파일에 저장"""
        try:
            # config 디렉토리가 없으면 생성
            config_dir = Path("config")
            config_dir.mkdir(exist_ok=True)
            
            # API 키 저장
            key_path = config_dir / "openai_key.txt"
            with open(key_path, 'w', encoding='utf-8') as f:
                f.write(api_key)
        except Exception as e:
            messagebox.showerror("오류", f"API 키 저장 중 오류가 발생했습니다: {str(e)}")
    
    def check_api_key(self):
        """현재 설정된 API 키 확인"""
        try:
            key_path = Path("config/openai_key.txt")
            if key_path.exists():
                with open(key_path, 'r', encoding='utf-8') as f:
                    api_key = f.read().strip()
                
                if api_key and api_key != "your_openai_api_key_here":
                    # API 키의 처음 7글자와 마지막 4글자만 표시
                    masked_key = api_key[:7] + "*" * (len(api_key) - 11) + api_key[-4:]
                    messagebox.showinfo("API 키 확인", f"현재 설정된 OpenAI API 키:\n{masked_key}")
                else:
                    messagebox.showwarning("API 키 확인", "OpenAI API 키가 설정되지 않았습니다.\n'설정 > OpenAI API 키 입력'에서 설정해주세요.")
            else:
                messagebox.showwarning("API 키 확인", "OpenAI API 키 파일이 존재하지 않습니다.\n'설정 > OpenAI API 키 입력'에서 설정해주세요.")
        except Exception as e:
            messagebox.showerror("오류", f"API 키 확인 중 오류가 발생했습니다: {str(e)}")
    
    def test_connection(self):
        """OpenAI API 연결 테스트"""
        if not self.openai_client:
            messagebox.showerror("오류", "OpenAI API 키가 설정되지 않았습니다.")
            return
        
        try:
            # 간단한 테스트 요청
            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": "안녕하세요"}],
                max_tokens=10
            )
            messagebox.showinfo("연결 성공", "OpenAI API 연결이 정상적으로 작동합니다!")
        except Exception as e:
            error_msg = str(e)
            if 'proxy' in error_msg.lower():
                messagebox.showerror("프록시 오류", 
                    f"프록시 설정으로 인한 연결 오류:\n{error_msg}\n\n"
                    f"'설정 > 프록시 문제 해결'을 참고하세요.")
            else:
                messagebox.showerror("연결 실패", f"OpenAI API 연결 실패:\n{error_msg}")
    
    def show_proxy_help(self):
        """프록시 문제 해결 도움말 표시"""
        help_text = """프록시 오류 해결 방법:

1. 네트워크 환경 확인
   • 회사/학교 네트워크에서는 프록시가 설정되어 있을 수 있습니다
   • 네트워크 관리자에게 OpenAI API 접근 권한을 요청하세요

2. VPN 설정 확인
   • VPN 사용 중이라면 잠시 끄고 시도해보세요
   • 또는 다른 서버 위치로 변경해보세요

3. 방화벽 설정
   • Windows Defender 또는 안티바이러스에서 Python을 허용하세요
   • 이 프로그램을 방화벽 예외로 추가하세요

4. 환경 변수 확인
   • 시스템 환경 변수에서 HTTP_PROXY, HTTPS_PROXY 제거
   • 명령 프롬프트에서: set HTTP_PROXY= 및 set HTTPS_PROXY=

5. 인터넷 연결
   • 브라우저에서 https://api.openai.com 접속 가능한지 확인
   • DNS 설정을 8.8.8.8, 8.8.4.4로 변경해보세요

6. 다른 네트워크에서 시도
   • 휴대폰 핫스팟 등 다른 인터넷 연결로 테스트해보세요"""

        # 도움말 창 생성
        help_window = tk.Toplevel(self.root)
        help_window.title("프록시 문제 해결")
        help_window.geometry("600x500")
        
        text_widget = scrolledtext.ScrolledText(help_window, wrap=tk.WORD, font=('맑은 고딕', 10))
        text_widget.pack(fill='both', expand=True, padx=10, pady=10)
        text_widget.insert('1.0', help_text)
        text_widget.config(state='disabled')
    
    def show_prompt_options(self):
         """프롬프트 옵션 설정 창"""
         options_window = tk.Toplevel(self.root)
         options_window.title("프롬프트 옵션 설정")
         options_window.geometry("500x400")
         options_window.resizable(False, False)
         
         # 메인 프레임
         main_frame = ttk.Frame(options_window, padding=20)
         main_frame.pack(fill='both', expand=True)
         
         # 제목
         title_label = ttk.Label(main_frame, text="차트 정리 옵션", font=('맑은 고딕', 14, 'bold'))
         title_label.pack(pady=(0, 20))
         
         # 언급되지 않은 항목 표시 여부
         show_frame = ttk.LabelFrame(main_frame, text="언급되지 않은 항목 처리", padding=10)
         show_frame.pack(fill='x', pady=10)
         
         self.show_unmentioned_var = tk.BooleanVar(value=self.prompt_options['show_unmentioned'])
         show_check = ttk.Checkbutton(
             show_frame, 
             text="언급되지 않은 항목을 차트에 포함", 
             variable=self.show_unmentioned_var,
             command=self.update_prompt_options
         )
         show_check.pack(anchor='w')
         
         # 언급되지 않은 항목 표시 텍스트
         text_frame = ttk.LabelFrame(main_frame, text="표시 텍스트 설정", padding=10)
         text_frame.pack(fill='x', pady=10)
         
         ttk.Label(text_frame, text="언급되지 않은 항목 표시 텍스트:").pack(anchor='w')
         
         self.unmentioned_text_var = tk.StringVar(value=self.prompt_options['unmentioned_text'])
         text_entry = ttk.Entry(text_frame, textvariable=self.unmentioned_text_var, width=30)
         text_entry.pack(anchor='w', pady=5)
         text_entry.bind('<KeyRelease>', lambda e: self.update_prompt_options())
         
         # 예시
         example_frame = ttk.LabelFrame(main_frame, text="예시", padding=10)
         example_frame.pack(fill='x', pady=10)
         
         example_text = f"""현재 설정:
• 언급되지 않은 항목 표시: {'예' if self.prompt_options['show_unmentioned'] else '아니오'}
• 표시 텍스트: {self.prompt_options['unmentioned_text']}

예시 결과:
- 주호소: 우울감 2개월
- 최근의 기분: {'언급없음' if self.prompt_options['show_unmentioned'] else '(표시 안함)'}
- 주요 증상: 수면장애, 식욕감소
- 수면: {'언급없음' if self.prompt_options['show_unmentioned'] else '(표시 안함)'}"""
         
         example_label = ttk.Label(example_frame, text=example_text, justify='left')
         example_label.pack(anchor='w')
         
         # 버튼
         button_frame = ttk.Frame(main_frame)
         button_frame.pack(fill='x', pady=20)
         
         ttk.Button(button_frame, text="확인", command=lambda: [self.update_prompt_options(), options_window.destroy()]).pack(side='right', padx=5)
         ttk.Button(button_frame, text="기본값으로 복원", command=self.reset_prompt_options).pack(side='right', padx=5)
    
    def update_prompt_options(self):
        """프롬프트 옵션 업데이트"""
        self.prompt_options['show_unmentioned'] = self.show_unmentioned_var.get()
        self.prompt_options['unmentioned_text'] = self.unmentioned_text_var.get()
    
    def reset_prompt_options(self):
         """프롬프트 옵션을 기본값으로 복원"""
         self.prompt_options = {
             'show_unmentioned': True,
             'unmentioned_text': '언급없음'
         }
         self.show_unmentioned_var.set(True)
         self.unmentioned_text_var.set('언급없음')
    
    def create_first_visit_tab(self):
        """초진 정리 탭 생성"""
        first_visit_frame = ttk.Frame(self.notebook)
        self.notebook.add(first_visit_frame, text="초진 정리")
        
        # 입력 영역
        input_frame = ttk.LabelFrame(first_visit_frame, text="환자 정보 입력", padding=10)
        input_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        ttk.Label(input_frame, text="환자 정보를 입력하세요:").pack(anchor='w')
        
        # 입력 텍스트 영역 (조절 가능한 크기)
        input_text_frame = ttk.Frame(input_frame)
        input_text_frame.pack(fill='both', expand=True, pady=5)
        
        self.first_visit_input = scrolledtext.ScrolledText(
            input_text_frame, 
            wrap=tk.WORD,
            font=('맑은 고딕', 10)
        )
        self.first_visit_input.pack(side='left', fill='both', expand=True)
        
        # 세로 크기 조절 슬라이더
        v_scale_frame = ttk.Frame(input_text_frame)
        v_scale_frame.pack(side='right', fill='y')
        
        ttk.Label(v_scale_frame, text="높이").pack()
        self.first_visit_height_scale = ttk.Scale(
            v_scale_frame, 
            from_=5, 
            to=30, 
            orient='vertical',
            command=self.adjust_first_visit_height
        )
        self.first_visit_height_scale.set(10)
        self.first_visit_height_scale.pack(fill='y', padx=5)
        
        # 버튼
        button_frame = ttk.Frame(first_visit_frame)
        button_frame.pack(fill='x', padx=10, pady=5)
        
        self.first_visit_clear_button = ttk.Button(
            button_frame, 
            text="Clear", 
            command=self.clear_first_visit
        )
        self.first_visit_clear_button.pack(side='left')
        
        self.first_visit_copy_button = ttk.Button(
            button_frame, 
            text="복사", 
            command=self.copy_first_visit_result
        )
        self.first_visit_copy_button.pack(side='right', padx=5)
        
        self.first_visit_button = ttk.Button(
            button_frame, 
            text="초진 정리", 
            command=self.process_first_visit
        )
        self.first_visit_button.pack(side='right')
        
        # 결과 영역
        result_frame = ttk.LabelFrame(first_visit_frame, text="정리된 결과", padding=10)
        result_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.first_visit_output = scrolledtext.ScrolledText(
            result_frame, 
            height=15, 
            wrap=tk.WORD,
            font=('맑은 고딕', 10),
            state='disabled'
        )
        self.first_visit_output.pack(fill='both', expand=True)
    
    def create_follow_up_tab(self):
        """재진 정리 탭 생성"""
        follow_up_frame = ttk.Frame(self.notebook)
        self.notebook.add(follow_up_frame, text="재진 정리")
        
        # 입력 영역
        input_frame = ttk.LabelFrame(follow_up_frame, text="환자 정보 입력", padding=10)
        input_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        ttk.Label(input_frame, text="환자 정보를 입력하세요:").pack(anchor='w')
        
        # 입력 텍스트 영역 (조절 가능한 크기)
        input_text_frame = ttk.Frame(input_frame)
        input_text_frame.pack(fill='both', expand=True, pady=5)
        
        self.follow_up_input = scrolledtext.ScrolledText(
            input_text_frame, 
            wrap=tk.WORD,
            font=('맑은 고딕', 10)
        )
        self.follow_up_input.pack(side='left', fill='both', expand=True)
        
        # 세로 크기 조절 슬라이더
        v_scale_frame = ttk.Frame(input_text_frame)
        v_scale_frame.pack(side='right', fill='y')
        
        ttk.Label(v_scale_frame, text="높이").pack()
        self.follow_up_height_scale = ttk.Scale(
            v_scale_frame, 
            from_=5, 
            to=30, 
            orient='vertical',
            command=self.adjust_follow_up_height
        )
        self.follow_up_height_scale.set(10)
        self.follow_up_height_scale.pack(fill='y', padx=5)
        
        # 버튼
        button_frame = ttk.Frame(follow_up_frame)
        button_frame.pack(fill='x', padx=10, pady=5)
        
        self.follow_up_clear_button = ttk.Button(
            button_frame, 
            text="Clear", 
            command=self.clear_follow_up
        )
        self.follow_up_clear_button.pack(side='left')
        
        self.follow_up_copy_button = ttk.Button(
            button_frame, 
            text="복사", 
            command=self.copy_follow_up_result
        )
        self.follow_up_copy_button.pack(side='right', padx=5)
        
        self.follow_up_button = ttk.Button(
            button_frame, 
            text="재진 정리", 
            command=self.process_follow_up
        )
        self.follow_up_button.pack(side='right')
        
        # 결과 영역
        result_frame = ttk.LabelFrame(follow_up_frame, text="정리된 결과", padding=10)
        result_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.follow_up_output = scrolledtext.ScrolledText(
            result_frame, 
            height=15, 
            wrap=tk.WORD,
            font=('맑은 고딕', 10),
            state='disabled'
        )
        self.follow_up_output.pack(fill='both', expand=True)
    
    def create_follow_up_comparison_tab(self):
        """재진 정리2 탭 생성 (이전 진료와 현재 진료 비교)"""
        comparison_frame = ttk.Frame(self.notebook)
        self.notebook.add(comparison_frame, text="재진 정리2")
        
        # 1. 이전 진료 정보 입력 섹션
        previous_frame = ttk.LabelFrame(comparison_frame, text="1. 이전 진료 정보 입력", padding=10)
        previous_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        ttk.Label(previous_frame, text="이전 진료 정보를 입력하세요:").pack(anchor='w')
        
        # 입력 텍스트 영역 (크기 조절 가능)
        input_text_frame = ttk.Frame(previous_frame)
        input_text_frame.pack(fill='both', expand=True, pady=5)
        
        self.previous_visit_input = scrolledtext.ScrolledText(
            input_text_frame, 
            wrap=tk.WORD,
            font=('맑은 고딕', 10),
            height=8
        )
        self.previous_visit_input.pack(side='left', fill='both', expand=True)
        
        # 세로 크기 조절 슬라이더
        v_scale_frame = ttk.Frame(input_text_frame)
        v_scale_frame.pack(side='right', fill='y')
        
        ttk.Label(v_scale_frame, text="높이").pack()
        self.previous_visit_height_scale = ttk.Scale(
            v_scale_frame, 
            from_=5, 
            to=20, 
            orient='vertical',
            command=self.adjust_previous_visit_height
        )
        self.previous_visit_height_scale.set(8)
        self.previous_visit_height_scale.pack(fill='y', padx=5)
        


        # 2. 현재 진료 정보 입력 섹션
        current_frame = ttk.LabelFrame(comparison_frame, text="2. 현재 진료 정보 입력", padding=10)
        current_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        ttk.Label(current_frame, text="현재 진료 정보를 입력하세요:").pack(anchor='w')
        
        # 입력 텍스트 영역 (크기 조절 가능)
        input_text_frame = ttk.Frame(current_frame)
        input_text_frame.pack(fill='both', expand=True, pady=5)
        
        self.current_visit_input = scrolledtext.ScrolledText(
            input_text_frame, 
            wrap=tk.WORD,
            font=('맑은 고딕', 10),
            height=8
        )
        self.current_visit_input.pack(side='left', fill='both', expand=True)
        
        # 세로 크기 조절 슬라이더
        v_scale_frame = ttk.Frame(input_text_frame)
        v_scale_frame.pack(side='right', fill='y')
        
        ttk.Label(v_scale_frame, text="높이").pack()
        self.current_visit_height_scale = ttk.Scale(
            v_scale_frame, 
            from_=5, 
            to=20, 
            orient='vertical',
            command=self.adjust_current_visit_height
        )
        self.current_visit_height_scale.set(8)
        self.current_visit_height_scale.pack(fill='y', padx=5)
        


        # 중간에 통합된 버튼들
        button_frame = ttk.Frame(comparison_frame)
        button_frame.pack(fill='x', padx=10, pady=10)
        ttk.Button(button_frame, text="Clear", command=self.clear_comparison).pack(side="left", padx=(0, 5))
        ttk.Button(button_frame, text="복사", command=self.copy_comparison_result).pack(side="left", padx=(0, 5))
        ttk.Button(button_frame, text="진료정보 정리", command=self.process_comparison).pack(side="left")

        # 3. 이전 진료를 바탕으로 한 현재 진료 정보 결과 섹션
        comparison_result_frame = ttk.LabelFrame(comparison_frame, text="3. 이전 진료를 바탕으로 한 현재 진료 정보 결과", padding=10)
        comparison_result_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        # 현재진료 요약 결과 영역
        self.comparison_output = scrolledtext.ScrolledText(
            comparison_result_frame, 
            height=10, 
            wrap=tk.WORD,
            font=('맑은 고딕', 10),
            state='disabled'
        )
        self.comparison_output.pack(fill='both', expand=True, pady=5)
    
    def process_first_visit(self):
        """초진 정리 처리"""
        if not self.openai_client:
            messagebox.showerror("오류", "OpenAI API 키가 설정되지 않았습니다.")
            return
        
        user_input = self.first_visit_input.get("1.0", tk.END).strip()
        if not user_input:
            messagebox.showwarning("경고", "입력 텍스트가 없습니다.")
            return
        
        try:
            self.first_visit_button.config(state='disabled')
            self.root.config(cursor="wait")
            self.root.update()
            
            # 프롬프트 옵션에 따른 지시사항 생성
            unmentioned_instruction = ""
            if self.prompt_options['show_unmentioned']:
                unmentioned_instruction = f"\n\n중요: 환자 정보에서 언급되지 않은 항목은 '{self.prompt_options['unmentioned_text']}'로 표시해주세요."
            else:
                unmentioned_instruction = "\n\n중요: 환자 정보에서 언급되지 않은 항목은 차트에 포함하지 마세요."
            
            prompt = f"""다음 환자 정보를 정신과 초진 차트 형식으로 정리해주세요:

{user_input}

다음 항목들로 정리해주세요(입력에 있는 정보만 사용):
- 면담 내용: 환자 핵심 발언 1~3개를 짧게 인용("...")하고, 맥락/배경/유발요인을 간결히 기술(증상 세부 항목 반복 최소화)
- 주호소와 시작된 기간: 대표 증상 1가지만 선택, 발생 시점/기간 포함
- 최근의 기분
- 주요 증상: (공황이면 빈도(주 몇 회), 최근 발작 시기, 지속시간, 광장공포증 여부 포함)
- 수면: 입면 양상, 분절, 취침/수면 지속/기상 시간
- 식욕: 폭식 여부(주기), 구토 여부
- 자살사고: 사고만/계획성/구체성/시도·자해 여부/최근 시기
- 행동 변화
- 대인관계 변화
- 관찰된 행동/태도: 면담 중 비언어적 단서(예: 시선 회피, 한숨, 울먹임, 말 수 감소 등)
- 외부 진단/검사 결과: (반드시 포함) 타기관/타의사/검사명(예: CAT, QEEG 등), 결과 진단명(예: ADHD, bipolar), 수검 시기(알려진 경우), 근거 출처 표기 [환자 진술/서류 확인], 본원에서의 확정 여부(미확정 시 '추가 평가 필요'로 명시)
- 중요 사건/트라우마: (반드시 포함) 성폭력/성추행/학대/중대 사건은 사실관계 요지(누가-무엇-언제)와 현재 증상/기능에 미치는 영향. 가능한 경우 환자 발언을 1문장 인용
- 신체 질환 과거력
- 정신과 과거력
- 가족력
- 직업 및 사회 기능
- 음주/흡연
- 교우관계
- 법적/행정 이슈 및 안전: 신고 여부, 보호조치/학교·기관 개입 여부, 당면 위험이 있으면 '안전 계획 필요'로 표기
- 약물 사용 및 반응: 과거/현재 약물, 용량 언급 시 기록, 효과/부작용, 중단 사유
- 위험/보호 요인 요약: 자살·자해/대인폭력 위험 신호와 보호 요인(가족 지지, 치료 의지 등)
- 서사형 요약(3문장 이내): 면담 핵심 흐름을 원인-현재 상태-추가 평가/치료 필요성 순으로 간결히 요약

중요한 규칙:
1) 오직 입력된 정보만 사용(추론·가정 금지). '가능성', '의심' 등의 표현은 입력에 있을 때만 사용
2) 환자 원문 표현은 따옴표로 짧게 인용하고, 의학적 해석은 인용 바깥에 기술
3) 각 항목은 "- 항목명: 내용" 한 줄 형식, 복잡한 내용만 줄바꿈 최소화
4) 문체는 "~했음", "~임" 등 간결한 어미 사용. "~습니다", "~입니다" 등 긴 어미 사용 금지
5) 공황·수면·식욕·자살사고는 세부 포맷 준수
6) '외부 진단/검사 결과', '중요 사건/트라우마', '약물 사용 및 반응', '법적/행정 이슈 및 안전', '위험/보호 요인 요약' 항목은 입력에 관련 내용이 없으면 출력에서 완전히 제외
7) 서사형 요약은 새로운 정보 추가 금지, 위 내용만 압축
{unmentioned_instruction}"""

            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "당신은 정신과 의사입니다. 환자 정보를 체계적으로 정리하는 전문가입니다."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2000,
                temperature=0.3
            )
            
            result = response.choices[0].message.content
            
            # 결과 출력
            self.first_visit_output.config(state='normal')
            self.first_visit_output.delete("1.0", tk.END)
            self.first_visit_output.insert("1.0", result)
            self.first_visit_output.config(state='disabled')
            
        except Exception as e:
            error_msg = str(e)
            if 'proxy' in error_msg.lower():
                messagebox.showerror("프록시 오류", 
                    f"프록시 설정으로 인한 오류가 발생했습니다:\n{error_msg}\n\n"
                    f"'설정 > 프록시 문제 해결'을 참고하세요.")
            else:
                messagebox.showerror("오류", f"처리 중 오류가 발생했습니다: {error_msg}")
        finally:
            self.first_visit_button.config(state='normal')
            self.root.config(cursor="")
    
    def process_follow_up(self):
        """재진 정리 처리"""
        if not self.openai_client:
            messagebox.showerror("오류", "OpenAI API 키가 설정되지 않았습니다.")
            return
        
        user_input = self.follow_up_input.get("1.0", tk.END).strip()
        if not user_input:
            messagebox.showwarning("경고", "입력 텍스트가 없습니다.")
            return
        
        try:
            self.follow_up_button.config(state='disabled')
            self.root.config(cursor="wait")
            self.root.update()
            
            # 프롬프트 옵션에 따른 지시사항 생성
            unmentioned_instruction = ""
            if self.prompt_options['show_unmentioned']:
                unmentioned_instruction = f"\n\n중요: 환자 정보에서 언급되지 않은 항목은 '{self.prompt_options['unmentioned_text']}'로 표시해주세요."
            else:
                unmentioned_instruction = "\n\n중요: 환자 정보에서 언급되지 않은 항목은 차트에 포함하지 마세요."
            
            prompt = f"""다음 환자 정보를 정신과 재진 차트 형식으로 정리해주세요:

{user_input}

다음 항목들로 정리해주세요(입력에 있는 정보만 사용):
- 면담 내용: 이번 회기 핵심 주제와 환자 발언 1~3개 인용("...")
- 최근의 기분
- 주요 증상: (공황이면 빈도(주 몇 회), 최근 발작 시기, 지속시간, 광장공포증 여부 포함)
- 수면: 입면 양상, 분절, 취침/수면 지속/기상 시간
- 식욕: 폭식 여부(주기), 구토 여부
- 자살사고: 사고만/계획성/구체성/시도·자해 여부/최근 시기
- 행동 변화
- 대인관계 변화
- 관찰된 행동/태도: 이번 면담 중 비언어적 단서
- 이전 면담 이후 변화: 증상 변화(호전/악화), 기능 변화, 스트레스 요인 변화
- 외부 진단/검사 결과 업데이트: (반드시 확인) 타기관/검사명/진단명, 시기, 근거 출처 [환자 진술/서류 확인], 본원 확정 여부
- 중요 사건/트라우마 업데이트: (반드시 확인) 성폭력/성추행/학대 등 사건 경과 및 현재 영향(있으면 인용 1문장)
- 약물 사용 및 반응: 순응도, 효과/부작용, 자의 중단 여부
- 법적/행정 이슈 및 안전: 신고/법적 진행, 보호조치, 위험이 있으면 '안전 계획 필요'로 표기
- 위험/보호 요인 변화 요약
- 서사형 요약(3문장 이내): 변화의 방향(왜/어떻게), 현재 핵심 쟁점, 다음 단계(추가 평가/치료)의 필요성

중요한 규칙:
1) 오직 입력된 정보만 사용(추론·가정 금지)
2) 환자 원문 표현은 따옴표로 짧게 인용, 의학적 정리는 인용 밖에
3) 각 항목은 "- 항목명: 내용" 한 줄 형식, 복잡한 내용만 줄바꿈 최소화
4) 문체는 "~했음", "~임" 등 간결한 어미 사용. "~습니다", "~입니다" 등 긴 어미 사용 금지
5) 공황·수면·식욕·자살사고 세부 포맷 준수
6) '외부 진단/검사 결과 업데이트', '중요 사건/트라우마 업데이트', '약물 사용 및 반응', '법적/행정 이슈 및 안전', '위험/보호 요인 변화 요약' 항목은 입력에 관련 내용이 없으면 출력에서 완전히 제외
7) 서사형 요약은 새로운 정보 추가 금지
{unmentioned_instruction}"""

            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "당신은 정신과 의사입니다. 환자 정보를 체계적으로 정리하는 전문가입니다."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.3
            )
            
            result = response.choices[0].message.content
            
            # 결과 출력
            self.follow_up_output.config(state='normal')
            self.follow_up_output.delete("1.0", tk.END)
            self.follow_up_output.insert("1.0", result)
            self.follow_up_output.config(state='disabled')
            
        except Exception as e:
            error_msg = str(e)
            if 'proxy' in error_msg.lower():
                messagebox.showerror("프록시 오류", 
                    f"프록시 설정으로 인한 오류가 발생했습니다:\n{error_msg}\n\n"
                    f"'설정 > 프록시 문제 해결'을 참고하세요.")
            else:
                messagebox.showerror("오류", f"처리 중 오류가 발생했습니다: {error_msg}")
        finally:
            self.follow_up_button.config(state='normal')
            self.root.config(cursor="")
    
    def process_previous_visit(self):
        """이전 진료 정보 입력 처리"""
        if not self.openai_client:
            messagebox.showerror("오류", "OpenAI API 키가 설정되지 않았습니다.")
            return
        
        user_input = self.previous_visit_input.get("1.0", tk.END).strip()
        if not user_input:
            messagebox.showwarning("경고", "이전 진료 정보가 없습니다.")
            return
        
        try:
            self.previous_visit_button.config(state='disabled')
            self.root.config(cursor="wait")
            self.root.update()
            
            unmentioned_instruction = ""
            if self.prompt_options['show_unmentioned']:
                unmentioned_instruction = f"\n\n중요: 이전 진료 정보에서 언급되지 않은 항목은 '{self.prompt_options['unmentioned_text']}'로 표시해주세요."
            else:
                unmentioned_instruction = "\n\n중요: 이전 진료 정보에서 언급되지 않은 항목은 차트에 포함하지 마세요."

            prompt = f"""이전 진료 정보를 정신과 차트 형식으로 정리해주세요:

{user_input}

다음 항목들로 정리해주세요(입력에 있는 정보만 사용):
- 면담 내용: 이전 면담 중 핵심 주제와 환자 발언 1~3개 인용("...")
- 최근의 기분
- 주요 증상: (공황이면 빈도(주 몇 회), 최근 발작 시기, 지속시간, 광장공포증 여부 포함)
- 수면: 입면 양상, 분절, 취침/수면 지속/기상 시간
- 식욕: 폭식 여부(주기), 구토 여부
- 자살사고: 사고만/계획성/구체성/시도·자해 여부/최근 시기
- 행동 변화
- 대인관계 변화
- 관찰된 행동/태도: 이전 면담 중 비언어적 단서
- 이전 면담 이후 변화: 증상 변화(호전/악화), 기능 변화, 스트레스 요인 변화
- 외부 진단/검사 결과 업데이트: (반드시 확인) 타기관/검사명/진단명, 시기, 근거 출처 [환자 진술/서류 확인], 본원 확정 여부
- 중요 사건/트라우마 업데이트: (반드시 확인) 성폭력/성추행/학대 등 사건 경과 및 현재 영향(있으면 인용 1문장)
- 약물 사용 및 반응: 순응도, 효과/부작용, 자의 중단 여부
- 법적/행정 이슈 및 안전: 신고/법적 진행, 보호조치, 위험이 있으면 '안전 계획 필요'로 표기
- 위험/보호 요인 변화 요약
- 서사형 요약(3문장 이내): 변화의 방향(왜/어떻게), 현재 핵심 쟁점, 다음 단계(추가 평가/치료)의 필요성

중요한 규칙:
1) 오직 입력된 정보만 사용(추론·가정 금지)
2) 환자 원문 표현은 따옴표로 짧게 인용, 의학적 정리는 인용 밖에
3) 각 항목은 "- 항목명: 내용" 한 줄 형식, 복잡한 내용만 줄바꿈 최소화
4) 문체는 "~했음", "~임" 등 간결한 어미 사용. "~습니다", "~입니다" 등 긴 어미 사용 금지
5) 공황·수면·식욕·자살사고 세부 포맷 준수
6) '외부 진단/검사 결과 업데이트', '중요 사건/트라우마 업데이트', '약물 사용 및 반응', '법적/행정 이슈 및 안전', '위험/보호 요인 변화 요약' 항목은 입력에 관련 내용이 없으면 출력에서 완전히 제외
7) 서사형 요약은 새로운 정보 추가 금지
{unmentioned_instruction}"""

            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "당신은 정신과 의사입니다. 환자 정보를 체계적으로 정리하는 전문가입니다."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.3
            )
            
            result = response.choices[0].message.content
            
            # 결과를 comparison_output에 저장 (임시 저장용)
            self.comparison_output.config(state='normal')
            self.comparison_output.delete("1.0", tk.END)
            self.comparison_output.insert("1.0", f"[이전 진료 정리 결과]\n\n{result}")
            self.comparison_output.config(state='disabled')
            
        except Exception as e:
            error_msg = str(e)
            if 'proxy' in error_msg.lower():
                messagebox.showerror("프록시 오류", 
                    f"프록시 설정으로 인한 오류가 발생했습니다:\n{error_msg}\n\n"
                    f"'설정 > 프록시 문제 해결'을 참고하세요.")
            else:
                messagebox.showerror("오류", f"처리 중 오류가 발생했습니다: {error_msg}")
        finally:
            self.previous_visit_button.config(state='normal')
            self.root.config(cursor="")

    def process_current_visit(self):
        """현재 진료 정보 입력 처리"""
        if not self.openai_client:
            messagebox.showerror("오류", "OpenAI API 키가 설정되지 않았습니다.")
            return
        
        user_input = self.current_visit_input.get("1.0", tk.END).strip()
        if not user_input:
            messagebox.showwarning("경고", "현재 진료 정보가 없습니다.")
            return
        
        try:
            self.current_visit_button.config(state='disabled')
            self.root.config(cursor="wait")
            self.root.update()
            
            unmentioned_instruction = ""
            if self.prompt_options['show_unmentioned']:
                unmentioned_instruction = f"\n\n중요: 현재 진료 정보에서 언급되지 않은 항목은 '{self.prompt_options['unmentioned_text']}'로 표시해주세요."
            else:
                unmentioned_instruction = "\n\n중요: 현재 진료 정보에서 언급되지 않은 항목은 차트에 포함하지 마세요."

            prompt = f"""현재 진료 정보를 정신과 차트 형식으로 정리해주세요:

{user_input}

다음 항목들로 정리해주세요(입력에 있는 정보만 사용):
- 면담 내용: 현재 면담 중 핵심 주제와 환자 발언 1~3개 인용("...")
- 최근의 기분
- 주요 증상: (공황이면 빈도(주 몇 회), 최근 발작 시기, 지속시간, 광장공포증 여부 포함)
- 수면: 입면 양상, 분절, 취침/수면 지속/기상 시간
- 식욕: 폭식 여부(주기), 구토 여부
- 자살사고: 사고만/계획성/구체성/시도·자해 여부/최근 시기
- 행동 변화
- 대인관계 변화
- 관찰된 행동/태도: 현재 면담 중 비언어적 단서
- 이전 면담 이후 변화: 증상 변화(호전/악화), 기능 변화, 스트레스 요인 변화
- 외부 진단/검사 결과 업데이트: (반드시 확인) 타기관/검사명/진단명, 시기, 근거 출처 [환자 진술/서류 확인], 본원 확정 여부
- 중요 사건/트라우마 업데이트: (반드시 확인) 성폭력/성추행/학대 등 사건 경과 및 현재 영향(있으면 인용 1문장)
- 약물 사용 및 반응: 순응도, 효과/부작용, 자의 중단 여부
- 법적/행정 이슈 및 안전: 신고/법적 진행, 보호조치, 위험이 있으면 '안전 계획 필요'로 표기
- 위험/보호 요인 변화 요약
- 서사형 요약(3문장 이내): 변화의 방향(왜/어떻게), 현재 핵심 쟁점, 다음 단계(추가 평가/치료)의 필요성

중요한 규칙:
1) 오직 입력된 정보만 사용(추론·가정 금지)
2) 환자 원문 표현은 따옴표로 짧게 인용, 의학적 정리는 인용 밖에
3) 각 항목은 "- 항목명: 내용" 한 줄 형식, 복잡한 내용만 줄바꿈 최소화
4) 문체는 "~했음", "~임" 등 간결한 어미 사용. "~습니다", "~입니다" 등 긴 어미 사용 금지
5) 공황·수면·식욕·자살사고 세부 포맷 준수
6) '외부 진단/검사 결과 업데이트', '중요 사건/트라우마 업데이트', '약물 사용 및 반응', '법적/행정 이슈 및 안전', '위험/보호 요인 변화 요약' 항목은 입력에 관련 내용이 없으면 출력에서 완전히 제외
7) 서사형 요약은 새로운 정보 추가 금지
{unmentioned_instruction}"""

            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "당신은 정신과 의사입니다. 환자 정보를 체계적으로 정리하는 전문가입니다."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.3
            )
            
            result = response.choices[0].message.content
            
            # 결과를 comparison_output에 추가 (임시 저장용)
            current_content = self.comparison_output.get("1.0", tk.END).strip()
            self.comparison_output.config(state='normal')
            if current_content and not current_content.startswith("[이전 진료 정리 결과]"):
                self.comparison_output.delete("1.0", tk.END)
            self.comparison_output.insert("1.0", f"{current_content}\n\n[현재 진료 정리 결과]\n\n{result}")
            self.comparison_output.config(state='disabled')
            
        except Exception as e:
            error_msg = str(e)
            if 'proxy' in error_msg.lower():
                messagebox.showerror("프록시 오류", 
                    f"프록시 설정으로 인한 오류가 발생했습니다:\n{error_msg}\n\n"
                    f"'설정 > 프록시 문제 해결'을 참고하세요.")
            else:
                messagebox.showerror("오류", f"처리 중 오류가 발생했습니다: {error_msg}")
        finally:
            self.current_visit_button.config(state='normal')
            self.root.config(cursor="")

    def process_comparison(self):
        """이전 진료를 바탕으로 한 현재진료 요약 처리"""
        if not self.openai_client:
            messagebox.showerror("오류", "OpenAI API 키가 설정되지 않았습니다.")
            return
        
        try:
            self.comparison_output.config(state='normal')
            self.comparison_output.delete("1.0", tk.END)

            # 이전 진료 정보 (입력에서 직접 가져오기)
            previous_info = self.previous_visit_input.get("1.0", tk.END).strip()
            if not previous_info:
                self.comparison_output.insert("1.0", "이전 진료 정보가 없어 현재진료 요약을 생성할 수 없습니다.\n")
                self.comparison_output.config(state='disabled')
                return

            # 현재 진료 정보 (입력에서 직접 가져오기)
            current_info = self.current_visit_input.get("1.0", tk.END).strip()
            if not current_info:
                self.comparison_output.insert("1.0", "현재 진료 정보가 없어 요약을 생성할 수 없습니다.\n")
                self.comparison_output.config(state='disabled')
                return

            # 이전 진료를 바탕으로 한 현재진료 요약 프롬프트
            prompt = f"""이전 진료 정보를 바탕으로 현재 진료 정보를 요약해주세요.

이전 진료 정보:
{previous_info}

현재 진료 정보:
{current_info}

이전 진료 정보를 참고하여 현재 진료를 다음 항목들로 요약해주세요:
1. 주요 증상 및 변화: 이전 진료 대비 현재 증상의 주요 변화점
2. 치료 반응 및 효과: 이전 치료의 효과와 현재 상태
3. 새로운 문제나 우려사항: 이전 진료에서 새롭게 나타난 문제
4. 기능적 상태 변화: 일상생활, 사회적 기능 등의 변화
5. 치료 계획 및 권고사항: 현재 상태에 따른 치료 방향

중요한 규칙:
1) 오직 입력된 정보만 사용(추론·가정 금지)
2) 이전 진료 정보를 바탕으로 현재 진료를 요약
3) 각 항목은 "- 항목명: 내용" 한 줄 형식, 복잡한 내용만 줄바꿈 최소화
4) 문체는 "~했음", "~임" 등 간결한 어미 사용. "~습니다", "~입니다" 등 긴 어미 사용 금지
5) 이전 진료와의 연속성을 고려한 요약 작성"""

            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "당신은 정신과 의사입니다. 환자 정보를 체계적으로 정리하는 전문가입니다."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.3
            )
            
            result = response.choices[0].message.content
            
            # 결과 출력
            self.comparison_output.insert("1.0", result)
            self.comparison_output.config(state='disabled')
            
        except Exception as e:
            error_msg = str(e)
            if 'proxy' in error_msg.lower():
                messagebox.showerror("프록시 오류", 
                    f"프록시 설정으로 인한 오류가 발생했습니다:\n{error_msg}\n\n"
                    f"'설정 > 프록시 문제 해결'을 참고하세요.")
            else:
                messagebox.showerror("오류", f"현재진료 요약 생성 중 오류가 발생했습니다: {error_msg}")
        finally:
            self.comparison_output.config(state='disabled')
            self.root.config(cursor="")

    # 유틸리티 함수들
    def adjust_first_visit_height(self, value):
        """초진 탭 입력 영역 높이 조절"""
        try:
            height = int(float(value))
            self.first_visit_input.config(height=height)
        except:
            pass
    
    def adjust_follow_up_height(self, value):
        """재진 탭 입력 영역 높이 조절"""
        try:
            height = int(float(value))
            self.follow_up_input.config(height=height)
        except:
            pass
    
    def adjust_previous_visit_height(self, value):
        """이전 진료 탭 입력 영역 높이 조절"""
        try:
            height = int(float(value))
            self.previous_visit_input.config(height=height)
        except:
            pass

    def adjust_current_visit_height(self, value):
        """현재 진료 탭 입력 영역 높이 조절"""
        try:
            height = int(float(value))
            self.current_visit_input.config(height=height)
        except:
            pass
    
    # 복사 함수들
    def copy_first_visit_result(self):
        """초진 정리 결과를 클립보드에 복사"""
        try:
            result_text = self.first_visit_output.get('1.0', tk.END).strip()
            if result_text:
                pyperclip.copy(result_text)
                messagebox.showinfo("복사 완료", "초진 정리 결과가 클립보드에 복사되었습니다.")
            else:
                messagebox.showwarning("복사 실패", "복사할 내용이 없습니다.")
        except Exception as e:
            messagebox.showerror("복사 오류", f"클립보드 복사 중 오류가 발생했습니다: {str(e)}")
    
    def copy_follow_up_result(self):
        """재진 정리 결과를 클립보드에 복사"""
        try:
            result_text = self.follow_up_output.get('1.0', tk.END).strip()
            if result_text:
                pyperclip.copy(result_text)
                messagebox.showinfo("복사 완료", "재진 정리 결과가 클립보드에 복사되었습니다.")
            else:
                messagebox.showwarning("복사 실패", "복사할 내용이 없습니다.")
        except Exception as e:
            messagebox.showerror("복사 오류", f"클립보드 복사 중 오류가 발생했습니다: {str(e)}")
    
    def copy_previous_visit_result(self):
        """이전 진료 입력 정보를 클립보드에 복사"""
        try:
            result_text = self.previous_visit_input.get('1.0', tk.END).strip()
            if result_text:
                pyperclip.copy(result_text)
                messagebox.showinfo("복사 완료", "이전 진료 입력 정보가 클립보드에 복사되었습니다.")
            else:
                messagebox.showwarning("복사 실패", "복사할 내용이 없습니다.")
        except Exception as e:
            messagebox.showerror("복사 오류", f"클립보드 복사 중 오류가 발생했습니다: {str(e)}")

    def copy_current_visit_result(self):
        """현재 진료 입력 정보를 클립보드에 복사"""
        try:
            result_text = self.current_visit_input.get('1.0', tk.END).strip()
            if result_text:
                pyperclip.copy(result_text)
                messagebox.showinfo("복사 완료", "현재 진료 입력 정보가 클립보드에 복사되었습니다.")
            else:
                messagebox.showwarning("복사 실패", "복사할 내용이 없습니다.")
        except Exception as e:
            messagebox.showerror("복사 오류", f"클립보드 복사 중 오류가 발생했습니다: {str(e)}")
    
    def copy_comparison_result(self):
        """비교 분석 결과를 클립보드에 복사"""
        try:
            result_text = self.comparison_output.get('1.0', tk.END).strip()
            if result_text:
                pyperclip.copy(result_text)
                messagebox.showinfo("복사 완료", "비교 분석 결과가 클립보드에 복사되었습니다.")
            else:
                messagebox.showwarning("복사 실패", "복사할 내용이 없습니다.")
        except Exception as e:
            messagebox.showerror("복사 오류", f"클립보드 복사 중 오류가 발생했습니다: {str(e)}")
    
    # Clear 함수들
    def clear_first_visit(self):
        """초진 정리 입력과 출력을 모두 지우기"""
        self.first_visit_input.delete('1.0', tk.END)
        self.first_visit_output.config(state='normal')
        self.first_visit_output.delete('1.0', tk.END)
        self.first_visit_output.config(state='disabled')
    
    def clear_follow_up(self):
        """재진 정리 입력과 출력을 모두 지우기"""
        self.follow_up_input.delete('1.0', tk.END)
        self.follow_up_output.config(state='normal')
        self.follow_up_output.delete('1.0', tk.END)
        self.follow_up_output.config(state='disabled')
    
    def clear_previous_visit(self):
        """이전 진료 입력을 지우기"""
        self.previous_visit_input.delete('1.0', tk.END)

    def clear_current_visit(self):
        """현재 진료 입력을 지우기"""
        self.current_visit_input.delete('1.0', tk.END)
    
    def clear_comparison(self):
        """재진 정리2 탭의 모든 입력과 결과를 지우기"""
        self.previous_visit_input.delete('1.0', tk.END)
        self.current_visit_input.delete('1.0', tk.END)
        self.comparison_output.config(state='normal')
        self.comparison_output.delete('1.0', tk.END)
        self.comparison_output.config(state='disabled')
    
    def show_help(self):
        """도움말 창 표시"""
        help_text = """🔑 OpenAI API 키 발급 및 사용 설정 방법

이 프로그램은 환자 진술을 정리하기 위해 OpenAI의 GPT 인공지능을 사용합니다.
정상적으로 사용하려면 **OpenAI API 키 생성 + 결제 정보 등록(Billing 설정)**이 모두 필요합니다.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 1단계. OpenAI 회원가입 및 로그인
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. 웹 브라우저에서 아래 주소로 접속하세요:
   → https://platform.openai.com/signup

2. 이메일 주소 또는 Google 계정으로 회원가입하세요.

3. 이미 계정이 있다면 아래 주소에서 로그인하세요:
   → https://platform.openai.com/login

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 2단계. API 키 생성
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. 로그인 후 상단 메뉴에서 [API Keys] 또는 아래 주소로 이동:
   → https://platform.openai.com/api-keys

2. "Create new secret key" 버튼을 클릭합니다.

3. 생성된 API 키(예: sk-로 시작하는 긴 문자열)를 복사합니다.
   ⚠️ 이 키는 **한 번만 보여지니 반드시 복사해 두세요!**

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 3단계. 결제 수단 등록 (Billing 설정)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
❗이 단계가 완료되어야 API 키가 작동합니다.

1. 아래 주소로 이동:
   → https://platform.openai.com/account/billing/overview

2. [Payment methods] 탭으로 이동 후,
   → "Add payment method" 버튼 클릭

3. 본인의 **신용카드 또는 체크카드 정보를 입력**합니다.
   - 국내외 비자/마스터 카드 모두 가능
   - 일부 체크카드는 등록되지 않을 수 있음

4. 등록이 완료되면 **Billing 활성화됨**  
   - 무료 크레딧이 제공되던 계정도 현재는 대부분 유료 등록이 필수입니다

💬 요금은 사용량 기준이며, 기본적으로 1달러 이하로도 사용 가능

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 4단계. API 키를 프로그램에 입력
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
방법 A: 프로그램 내 [설정 > OpenAI API 키 입력] 메뉴 이용
- 복사한 API 키를 붙여넣고 확인을 누르면 자동으로 저장됩니다.

방법 B: 수동 입력
- 프로그램 폴더 내 "config/openai_key.txt" 파일을 메모장으로 열고
- 복사한 API 키를 붙여넣고 저장합니다.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 5단계. 연결 테스트
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[설정 > 연결 테스트] 메뉴를 클릭해 OpenAI 서버와 정상적으로 연결되는지 확인하세요.
정상 연결되면 "API 연결 성공" 메시지가 표시됩니다.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💬 참고사항
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- 결제 정보는 등록 후에도 일정 금액 이상 사용 전까지 실제로 청구되지 않습니다.
- 사용량은 대시보드에서 실시간 확인 가능:
  → https://platform.openai.com/account/usage

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
❓ 문제가 발생했다면?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- 결제 카드 등록 후에도 오류가 난다면, VPN/프록시 문제일 수 있습니다.
- 프로그램 내 [설정 > 프록시 문제 해결] 메뉴를 참고해주세요.
- 추가 문의는 개발자에게 요청해주세요."""

        # 도움말 창 생성
        help_window = tk.Toplevel(self.root)
        help_window.title("도움말 - OpenAI API 키 설정")
        help_window.geometry("700x600")
        
        # 스크롤 가능한 텍스트 위젯
        text_widget = scrolledtext.ScrolledText(help_window, wrap=tk.WORD, font=('맑은 고딕', 10))
        text_widget.pack(fill='both', expand=True, padx=10, pady=10)
        text_widget.insert('1.0', help_text)
        text_widget.config(state='disabled')

def main():
    # 프로그램 시작 시 프록시 환경 변수 정리
    clean_proxy_environment()
    
    root = tk.Tk()
    app = MedicalChartApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
