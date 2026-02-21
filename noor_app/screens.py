"""
شاشات التطبيق المختلفة
"""
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.image import Image
from kivy.core.window import Window
from datetime import datetime
from database import (
    get_last_read, save_last_read, add_tasbih, get_tasbih_count,
    get_setting, update_settings
)
from islamic_data import ADHKAR_SABAH, ADHKAR_MASAA, DUAS, HADITH, PRAYER_NAMES, SURAHS
from khatma import update_khatma, get_khatma_pages
from achievements import check_achievements
import json
import os

class HomeScreen(Screen):
    """الشاشة الرئيسية"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'home'
        self.build_ui()
    
    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=15)
        
        # العنوان
        title = Label(
            text="نور - تطبيق ديني شامل",
            size_hint_y=0.1,
            font_size=28,
            bold=True
        )
        layout.add_widget(title)
        
        # شبكة الأزرار الرئيسية
        grid = GridLayout(cols=2, spacing=15, size_hint_y=0.7)
        
        buttons = [
            ("📖\nقراءة القرآن", 'quran'),
            ("🕌\nأوقات الصلاة", 'prayer'),
            ("🔔\nالأذكار", 'adhkar'),
            ("📿\nالتسبيح", 'tasbih'),
            ("🤲\nالأدعية", 'dua'),
            ("📚\nالأحاديث", 'hadith'),
            ("📊\nالإحصائيات", 'stats'),
            ("⚙️\nالإعدادات", 'settings')
        ]
        
        for text, screen_name in buttons:
            btn = Button(
                text=text,
                size_hint=(1, 1),
                background_color=(0.2, 0.6, 0.86, 1)
            )
            btn.bind(on_press=self.go_to_screen(screen_name))
            grid.add_widget(btn)
        
        layout.add_widget(grid)
        
        # الآية اليومية
        daily_ayah = Label(
            text="بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
            size_hint_y=0.2,
            font_size=18,
            italic=True
        )
        layout.add_widget(daily_ayah)
        
        self.add_widget(layout)
    
    def go_to_screen(self, name):
        def callback(instance):
            self.manager.current = name
        return callback


class QuranScreen(Screen):
    """شاشة قراءة القرآن"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'quran'
        self.current_surah = 1
        self.current_ayah = 1
        self.quran_data = None
        self.build_ui()
    
    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        # العنوان
        title = Label(text="📖 قراءة القرآن الكريم", size_hint_y=0.1, font_size=22, bold=True)
        layout.add_widget(title)
        
        # اختيار السورة
        surah_names = [s['name'] for s in SURAHS]
        # العرض في الـ Spinner يجب أن يكون اسم السورة فقط (القيمة تُطابق قائمة الأسماء)
        spinner = Spinner(
            text=SURAHS[0]['name'],
            values=surah_names,
            size_hint_y=0.1
        )
        spinner.bind(text=self.on_surah_selected)
        layout.add_widget(spinner)
        
        # منطقة الآيات - عرض كل الآيات في قائمة قابلة للتمرير
        scroll = ScrollView(size_hint=(1, 0.7))
        self.ayahs_layout = GridLayout(cols=1, spacing=8, size_hint_y=None)
        self.ayahs_layout.bind(minimum_height=self.ayahs_layout.setter('height'))
        scroll.add_widget(self.ayahs_layout)
        layout.add_widget(scroll)
        
        # الأزرار
        button_layout = BoxLayout(size_hint_y=0.1, spacing=10)
        
        prev_btn = Button(text="◀ السابقة")
        prev_btn.bind(on_press=self.prev_ayah)
        button_layout.add_widget(prev_btn)

        save_btn = Button(text="💾 حفظ")
        save_btn.bind(on_press=self.save_progress)
        button_layout.add_widget(save_btn)

        next_btn = Button(text="التالية ▶")
        next_btn.bind(on_press=self.next_ayah)
        button_layout.add_widget(next_btn)
        
        layout.add_widget(button_layout)
        
        # زر العودة
        back_btn = Button(text="◀ عودة", size_hint_y=0.05)
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'home'))
        layout.add_widget(back_btn)
        
        self.add_widget(layout)
    
    def on_surah_selected(self, spinner, text):
        for surah in SURAHS:
            if surah['name'] == text:
                self.current_surah = surah['number']
                self.current_ayah = 1
                self.update_ayah_display()
                break
    
    def update_ayah_display(self):
        surah = next((s for s in SURAHS if s['number'] == self.current_surah), None)
        # تأكد من تحميل بيانات المصحف إذا كانت متاحة
        if self.quran_data is None:
            self.load_quran_data()

        # افرغ قائمة العرض وأعد ملئها بكل الآيات
        self.ayahs_layout.clear_widgets()
        if not surah:
            return

        # رأس السورة
        header_label = Label(
            text=f"{surah['name']} - عدد الآيات: {surah.get('ayahs', '?')}",
            size_hint_y=None,
            height=40,
            font_size=18,
            bold=True
        )
        self.ayahs_layout.add_widget(header_label)

        total = surah.get('ayahs', 0)
        for i in range(1, total + 1):
            ayah_text = None
            try:
                if self.quran_data:
                    # حاول الحصول على النص بنفس الصيغ المدعومة سابقًا
                    if isinstance(self.quran_data, dict) and 'surahs' in self.quran_data:
                        sdata = self.quran_data['surahs'].get(str(self.current_surah))
                        if sdata and 'ayahs' in sdata and len(sdata['ayahs']) >= i:
                            ayah_text = sdata['ayahs'][i - 1]
                    if ayah_text is None and isinstance(self.quran_data, dict) and str(self.current_surah) in self.quran_data:
                        arr = self.quran_data.get(str(self.current_surah))
                        if isinstance(arr, list) and len(arr) >= i:
                            ayah_text = arr[i - 1]
                    if ayah_text is None and isinstance(self.quran_data, list):
                        sindex = self.current_surah - 1
                        if 0 <= sindex < len(self.quran_data):
                            sdata = self.quran_data[sindex]
                            if isinstance(sdata, dict) and 'ayahs' in sdata and len(sdata['ayahs']) >= i:
                                ayah_text = sdata['ayahs'][i - 1]
            except Exception:
                ayah_text = None

            display = ayah_text if ayah_text else f"(نص الآية غير متوفر)"
            label = Label(
                text=f"{i}. {display}",
                size_hint_y=None,
                height=80,
                font_size=16,
                markup=True
            )
            self.ayahs_layout.add_widget(label)

    def load_quran_data(self):
        try:
            path = os.path.join(os.path.dirname(__file__), 'quran.json')
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    if not content:
                        self.quran_data = None
                        return
                    self.quran_data = json.loads(content)
            else:
                self.quran_data = None
        except Exception:
            self.quran_data = None
    
    def prev_ayah(self, instance):
        if self.current_ayah > 1:
            self.current_ayah -= 1
            self.update_ayah_display()
    
    def next_ayah(self, instance):
        surah = next((s for s in SURAHS if s['number'] == self.current_surah), None)
        if surah and self.current_ayah < surah['ayahs']:
            self.current_ayah += 1
            self.update_ayah_display()
    
    def save_progress(self, instance):
        surah = next((s for s in SURAHS if s['number'] == self.current_surah), None)
        if surah:
            save_last_read(surah['name'], self.current_ayah)
            self.ayah_label.text += "\n✅ تم حفظ التقدم"


class PrayerScreen(Screen):
    """شاشة أوقات الصلاة"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'prayer'
        self.build_ui()
    
    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        title = Label(text="🕌 أوقات الصلاة", size_hint_y=0.1, font_size=22, bold=True)
        layout.add_widget(title)
        
        # قائمة الصلوات
        scroll = ScrollView()
        prayer_layout = GridLayout(cols=1, spacing=10, size_hint_y=None)
        prayer_layout.bind(minimum_height=prayer_layout.setter('height'))
        
        from islamic_data import PRAYER_TIMES
        
        for prayer_key, prayer_name in PRAYER_NAMES.items():
            prayer_box = BoxLayout(size_hint_y=None, height=50, spacing=10)
            
            prayer_label = Label(
                text=f"{prayer_name}",
                size_hint_x=0.6,
                font_size=18,
                bold=True
            )
            prayer_box.add_widget(prayer_label)
            
            time_label = Label(
                text=PRAYER_TIMES.get(prayer_key, "لم يتحدد"),
                size_hint_x=0.4,
                font_size=18
            )
            prayer_box.add_widget(time_label)
            
            prayer_layout.add_widget(prayer_box)
        
        scroll.add_widget(prayer_layout)
        layout.add_widget(scroll)
        
        # زر العودة
        back_btn = Button(text="◀ عودة", size_hint_y=0.1)
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'home'))
        layout.add_widget(back_btn)
        
        self.add_widget(layout)


class AdhkarScreen(Screen):
    """شاشة الأذكار"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'adhkar'
        self.current_adhkar_list = ADHKAR_SABAH
        self.build_ui()
    
    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        title = Label(text="🔔 الأذكار", size_hint_y=0.1, font_size=22, bold=True)
        layout.add_widget(title)
        
        # اختيار نوع الأذكار
        button_layout = BoxLayout(size_hint_y=0.1, spacing=10)
        
        sabah_btn = Button(text="أذكار الصباح")
        sabah_btn.bind(on_press=self.show_sabah)
        button_layout.add_widget(sabah_btn)
        
        masaa_btn = Button(text="أذكار المساء")
        masaa_btn.bind(on_press=self.show_masaa)
        button_layout.add_widget(masaa_btn)
        
        layout.add_widget(button_layout)
        
        # عرض الأذكار
        scroll = ScrollView()
        self.adhkar_layout = GridLayout(cols=1, spacing=10, size_hint_y=None)
        self.adhkar_layout.bind(minimum_height=self.adhkar_layout.setter('height'))
        
        self.display_adhkar()
        
        scroll.add_widget(self.adhkar_layout)
        layout.add_widget(scroll)
        
        # زر العودة
        back_btn = Button(text="◀ عودة", size_hint_y=0.1)
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'home'))
        layout.add_widget(back_btn)
        
        self.add_widget(layout)
    
    def display_adhkar(self):
        self.adhkar_layout.clear_widgets()
        for adhkar in self.current_adhkar_list:
            adhkar_box = BoxLayout(
                orientation='vertical',
                size_hint_y=None,
                height=120,
                padding=10,
                spacing=5
            )
            
            text_label = Label(
                text=adhkar['text'],
                size_hint_y=0.7,
                markup=True,
                font_size=16
            )
            adhkar_box.add_widget(text_label)
            
            count_label = Label(
                text=f"العدد: {adhkar['count']}",
                size_hint_y=0.3,
                font_size=12
            )
            adhkar_box.add_widget(count_label)
            
            self.adhkar_layout.add_widget(adhkar_box)
    
    def show_sabah(self, instance):
        self.current_adhkar_list = ADHKAR_SABAH
        self.display_adhkar()
    
    def show_masaa(self, instance):
        self.current_adhkar_list = ADHKAR_MASAA
        self.display_adhkar()


class TasbihScreen(Screen):
    """شاشة التسبيح"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'tasbih'
        self.count = 0
        self.build_ui()
    
    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=20)
        
        title = Label(text="📿 السبحة الإلكترونية", size_hint_y=0.1, font_size=22, bold=True)
        layout.add_widget(title)
        
        # عرض العداد
        self.counter_label = Label(
            text=str(self.count),
            size_hint_y=0.3,
            font_size=80,
            bold=True
        )
        layout.add_widget(self.counter_label)
        
        # الذكر
        dhikr_label = Label(
            text="سُبْحَانَ اللَّهِ\nالْحَمْدُ لِلَّهِ\nلَا إِلَهَ إِلَّا اللَّهُ\nاللَّهُ أَكْبَرُ",
            size_hint_y=0.2,
            font_size=18,
            markup=True
        )
        layout.add_widget(dhikr_label)
        
        # أزرار التحكم
        button_layout = BoxLayout(size_hint_y=0.25, spacing=10)
        
        plus_btn = Button(text="+", font_size=40)
        plus_btn.bind(on_press=self.increment)
        button_layout.add_widget(plus_btn)
        
        reset_btn = Button(text="إعادة تعيين")
        reset_btn.bind(on_press=self.reset)
        button_layout.add_widget(reset_btn)
        
        save_btn = Button(text="💾 حفظ")
        save_btn.bind(on_press=self.save)
        button_layout.add_widget(save_btn)
        
        layout.add_widget(button_layout)
        
        # زر العودة
        back_btn = Button(text="◀ عودة", size_hint_y=0.1)
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'home'))
        layout.add_widget(back_btn)
        
        self.add_widget(layout)
    
    def increment(self, instance):
        self.count += 1
        self.counter_label.text = str(self.count)
    
    def reset(self, instance):
        self.count = 0
        self.counter_label.text = "0"
    
    def save(self, instance):
        add_tasbih(self.count)
        self.counter_label.text = "✅ تم الحفظ"


class DuaScreen(Screen):
    """شاشة الأدعية"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'dua'
        self.build_ui()
    
    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        title = Label(text="🤲 الأدعية", size_hint_y=0.1, font_size=22, bold=True)
        layout.add_widget(title)
        
        # قائمة الأدعية
        scroll = ScrollView()
        dua_layout = GridLayout(cols=1, spacing=10, size_hint_y=None)
        dua_layout.bind(minimum_height=dua_layout.setter('height'))
        
        for dua in DUAS:
            dua_box = BoxLayout(
                orientation='vertical',
                size_hint_y=None,
                height=100,
                padding=10,
                spacing=5
            )
            
            title_label = Label(
                text=dua['title'],
                size_hint_y=0.3,
                font_size=16,
                bold=True
            )
            dua_box.add_widget(title_label)
            
            text_label = Label(
                text=dua['text'],
                size_hint_y=0.7,
                font_size=14,
                markup=True
            )
            dua_box.add_widget(text_label)
            
            dua_layout.add_widget(dua_box)
        
        scroll.add_widget(dua_layout)
        layout.add_widget(scroll)
        
        # زر العودة
        back_btn = Button(text="◀ عودة", size_hint_y=0.1)
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'home'))
        layout.add_widget(back_btn)
        
        self.add_widget(layout)


class HadithScreen(Screen):
    """شاشة الأحاديث"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'hadith'
        self.build_ui()
    
    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        title = Label(text="📚 الأحاديث الشريفة", size_hint_y=0.1, font_size=22, bold=True)
        layout.add_widget(title)
        
        # قائمة الأحاديث
        scroll = ScrollView()
        hadith_layout = GridLayout(cols=1, spacing=10, size_hint_y=None)
        hadith_layout.bind(minimum_height=hadith_layout.setter('height'))
        
        for hadith in HADITH:
            hadith_box = BoxLayout(
                orientation='vertical',
                size_hint_y=None,
                height=140,
                padding=10,
                spacing=5
            )
            
            text_label = Label(
                text=hadith['text'],
                size_hint_y=0.7,
                font_size=13,
                markup=True
            )
            hadith_box.add_widget(text_label)
            
            source_label = Label(
                text=f"المصدر: {hadith['source']}",
                size_hint_y=0.3,
                font_size=11,
                italic=True
            )
            hadith_box.add_widget(source_label)
            
            hadith_layout.add_widget(hadith_box)
        
        scroll.add_widget(hadith_layout)
        layout.add_widget(scroll)
        
        # زر العودة
        back_btn = Button(text="◀ عودة", size_hint_y=0.1)
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'home'))
        layout.add_widget(back_btn)
        
        self.add_widget(layout)


class StatisticsScreen(Screen):
    """شاشة الإحصائيات"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'stats'
        self.build_ui()
    
    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        title = Label(text="📊 الإحصائيات", size_hint_y=0.1, font_size=22, bold=True)
        layout.add_widget(title)
        
        # الإحصائيات
        stats_layout = GridLayout(cols=2, spacing=20, size_hint_y=0.7)
        
        stats = [
            ("عدد التسبيحات اليوم", str(get_tasbih_count())),
            ("الختمات المكتملة", "1"),
            ("الآيات المقروءة", "50"),
            ("الأذكار", "15")
        ]
        
        for label_text, value in stats:
            stat_box = BoxLayout(orientation='vertical', padding=10, spacing=5)
            
            label = Label(
                text=label_text,
                size_hint_y=0.4,
                font_size=14,
                bold=True
            )
            stat_box.add_widget(label)
            
            value_label = Label(
                text=value,
                size_hint_y=0.6,
                font_size=28,
                bold=True,
                color=(0.2, 0.6, 0.86, 1)
            )
            stat_box.add_widget(value_label)
            
            stats_layout.add_widget(stat_box)
        
        layout.add_widget(stats_layout)
        
        # زر العودة
        back_btn = Button(text="◀ عودة", size_hint_y=0.2)
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'home'))
        layout.add_widget(back_btn)
        
        self.add_widget(layout)


class SettingsScreen(Screen):
    """شاشة الإعدادات"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'settings'
        self.build_ui()
    
    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=15)
        
        title = Label(text="⚙️ الإعدادات", size_hint_y=0.1, font_size=22, bold=True)
        layout.add_widget(title)
        
        # خيارات الإعدادات
        settings_layout = GridLayout(cols=1, spacing=10, size_hint_y=0.6)
        
        # الوضع الليلي
        dark_mode_layout = BoxLayout(size_hint_y=0.2)
        dark_mode_label = Label(text="الوضع الليلي", size_hint_x=0.7)
        dark_mode_btn = Button(text="تفعيل", size_hint_x=0.3)
        dark_mode_btn.bind(on_press=self.toggle_dark_mode)
        dark_mode_layout.add_widget(dark_mode_label)
        dark_mode_layout.add_widget(dark_mode_btn)
        settings_layout.add_widget(dark_mode_layout)
        
        # التنبيهات
        notification_layout = BoxLayout(size_hint_y=0.2)
        notification_label = Label(text="التنبيهات", size_hint_x=0.7)
        notification_btn = Button(text="تفعيل", size_hint_x=0.3)
        notification_layout.add_widget(notification_label)
        notification_layout.add_widget(notification_btn)
        settings_layout.add_widget(notification_layout)
        
        # حجم الخط
        font_layout = BoxLayout(size_hint_y=0.2)
        font_label = Label(text="حجم الخط", size_hint_x=0.7)
        font_spinner = Spinner(
            text="متوسط",
            values=["صغير", "متوسط", "كبير"],
            size_hint_x=0.3
        )
        font_layout.add_widget(font_label)
        font_layout.add_widget(font_spinner)
        settings_layout.add_widget(font_layout)
        
        layout.add_widget(settings_layout)
        
        # زر العودة
        back_btn = Button(text="◀ عودة", size_hint_y=0.2)
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'home'))
        layout.add_widget(back_btn)
        
        self.add_widget(layout)
    
    def toggle_dark_mode(self, instance):
        current = get_setting("dark_mode", "true")
        new_value = "false" if current == "true" else "true"
        update_settings("dark_mode", new_value)
        instance.text = "تعطيل" if new_value == "true" else "تفعيل"
