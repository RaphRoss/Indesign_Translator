from translations import translations, load_translation_text
from utils import check_and_install_modules, is_valid_api_key, load_api_key, load_api_config, save_api_key

check_and_install_modules()

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import threading
import datetime
import os
import zipfile
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import shutil
import tempfile
from copy import copy
from batch_translation import BatchCheckpoint, group_items, request_batch
import pandas as pd

current_language = 'en'
stop_translation = False

long_messages = load_translation_text()

def translate_ui():
    lang = translations[current_language]
    root.title(lang['title'])
    dir_path_label.config(text=lang['dir_path'])
    browse_dir_button.config(text=lang['browse_dir'])
    langs_selected_label.config(text=lang['langs_selected'])
    api_key_label.config(text=lang['api_key'])
    save_key_button.config(text=lang['save_key'])
    glossary_label.config(text=lang['glossary'], state=tk.DISABLED)
    translate_button.config(text=lang['translate'])
    stop_button.config(text=lang['stop'])
    progress_label.config(text=lang['progress'].format(percentage=0))
    english_checkbutton.config(text=lang['english'])
    german_checkbutton.config(text=lang['german'])
    spanish_checkbutton.config(text=lang['spanish'])
    french_checkbutton.config(text=lang['french'])
    chinese_checkbutton.config(text=lang['chinese'])
    source_lang_label.config(text=lang['source_lang'])
    source_lang_menu.config(values=lang['languages'])
    glossary_button.config(text=lang['browse_glossary'])

def show_message(title_key, message_key, **kwargs):
    title = translations[current_language][title_key]
    message = translations[current_language][message_key].format(**kwargs)
    messagebox.showinfo(title, message)

def show_warning(title_key, message_key, **kwargs):
    title = translations[current_language][title_key]
    message = translations[current_language][message_key].format(**kwargs)
    messagebox.showwarning(title, message)

def show_error(title_key, message_key, **kwargs):
    title = translations[current_language][title_key]
    message = translations[current_language][message_key].format(**kwargs)
    messagebox.showerror(title, message)

def on_fr_click():
    global current_language
    current_language = 'fr'
    translate_ui()

def on_en_click():
    global current_language
    current_language = 'en'
    translate_ui()

def disable_buttons():
    for widget in (translate_button, browse_dir_button, api_key_entry, api_url_entry, model_entry, file_path_entry,
                   english_checkbutton, german_checkbutton, spanish_checkbutton, french_checkbutton, chinese_checkbutton,
                   toggle_button, save_key_button, fr, en, source_lang_menu,
                   glossary_button):
        widget.config(state=tk.DISABLED)

def enable_buttons():
    for widget in (translate_button, browse_dir_button, api_key_entry, api_url_entry, model_entry, file_path_entry,
                   english_checkbutton, german_checkbutton, spanish_checkbutton,
                   french_checkbutton, chinese_checkbutton, toggle_button, save_key_button, fr, en,
                   glossary_button):
        widget.config(state=tk.NORMAL)
    source_lang_menu.config(state='readonly')

def toggle_api_key_visibility():
    if api_key_entry.cget('show') == '*':
        api_key_entry.config(show='')
        toggle_button.config(image=hide_image)
    else:
        api_key_entry.config(show='*')
        toggle_button.config(image=show_image)

def on_glossary_select():
    glossary_path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx;*.xls")])
    if glossary_path:
        translate_button.config(state=tk.NORMAL)
        glossary_preview.delete(0, tk.END)
        global glossary_file_path
        glossary_file_path = glossary_path
        glossary_preview.insert(tk.END, os.path.basename(glossary_path))
        if glossary_file_path:
            show_message('info', 'glossary_loaded')

def load_glossary(glossary_path):
    try:
        print(f"Chemin du fichier glossaire : {glossary_path}")
        df = pd.read_excel(glossary_path)
        print("Fichier Excel chargé avec succès")
        df.columns = df.columns.str.strip()

        if 'Source' not in df.columns or 'Target' not in df.columns:
            raise ValueError("Les colonnes 'Source' et 'Target' doivent être présentes dans le fichier Excel.")
        
        print("Colonnes Source et Target trouvées")
        df = df.dropna(subset=['Source', 'Target'])
        source_words = df["Source"].tolist()
        target_words = df["Target"].tolist()

        if len(source_words) != len(target_words):
            raise ValueError("Les colonnes Source et Target ne correspondent pas en longueur.")
        
        print(f"Mots source : {source_words}")
        print(f"Mots cible : {target_words}")
        glossary_dict = dict(zip(source_words, target_words))
        if not isinstance(glossary_dict, dict):

            raise ValueError("Erreur lors de la création du glossaire. Le glossaire n'est pas au format attendu.")
        
        print(f"Type de glossary_dict : {type(glossary_dict)}")
        print(f"Contenu de glossary_dict : {glossary_dict}")

        return glossary_dict

    except Exception as e:
        show_error('error', 'error_loading_glossary', error=str(e))
        print(f"Erreur lors du chargement du glossaire : {str(e)}")
        return None
    
def browse_directory():
    dir_path = filedialog.askdirectory(title=translations[current_language]['file_explorer_title'])
    if dir_path:
        idml_files = []
        for root, _, files in os.walk(dir_path):
            idml_files.extend([os.path.join(root, f) for f in files if f.endswith('.idml')])

        if idml_files:
            popup = tk.Toplevel()
            popup.title(translations[current_language]['popup_title'])
            popup.iconbitmap(icon_path)

            canvas = tk.Canvas(popup)
            scrollbar = ttk.Scrollbar(popup, orient="vertical", command=canvas.yview)
            scrollable_frame = ttk.Frame(canvas)

            scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)

            file_vars = {}
            for file in idml_files:
                var = tk.BooleanVar()
                file_vars[file] = var
                ttk.Checkbutton(scrollable_frame, text=os.path.relpath(file, dir_path), variable=var).pack(anchor='w')

            def select_all():
                for var in file_vars.values():
                    var.set(True)
            
            def deselect_all():
                for var in file_vars.values():
                    var.set(False)
            
            def confirm_selection():
                selected_files = [file for file, var in file_vars.items() if var.get()]
                file_path_entry.delete(0, tk.END)
                file_path_entry.insert(0, ';'.join(selected_files))
                popup.destroy()
            
            button_frame = ttk.Frame(popup)
            ttk.Button(button_frame, text=translations[current_language]['select_all'], command=select_all).pack(side='left', padx=5, pady=5)
            ttk.Button(button_frame, text=translations[current_language]['deselect_all'], command=deselect_all).pack(side='left', padx=5, pady=5)
            ttk.Button(button_frame, text=translations[current_language]['confirm'], command=confirm_selection).pack(side='left', padx=5, pady=5)
            button_frame.pack(side='bottom', pady=5)

            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")

def on_save_key():
    api_key = api_key_entry.get().strip()
    base_url = api_url_entry.get().strip()
    model = model_entry.get().strip()
    if is_valid_api_key(api_key) and base_url and model:
        save_api_key(api_key, base_url, model)
        show_message('info', 'saving_api_key')
    else:
        show_warning('warning', 'invalid_api_key')

def on_stop():
    global stop_translation
    stop_translation = True
    stop_button.config(state=tk.DISABLED)


def on_translate():
    global stop_translation
    stop_translation = False
    source_lang = source_lang_var.get()
    
    def run_translation():
        api_key = api_key_entry.get()
        if not is_valid_api_key(api_key):
            show_warning('warning', 'invalid_api_key')
            enable_buttons()
            return

        api_url = api_url_entry.get().strip().rstrip('/')
        model = model_entry.get().strip()
        if not api_url or not model:
            show_warning('warning', 'invalid_api_key')
            enable_buttons()
            return

        files = file_path_entry.get().split(';')
        if not files or files == ['']:
            show_warning('warning', 'warning_no_files')
            enable_buttons()
            return

        selected_languages = []
        if english_var.get():
            selected_languages.append("EN-US")
        if german_var.get():
            selected_languages.append("DE")
        if spanish_var.get():
            selected_languages.append("ES")
        if french_var.get():
            selected_languages.append("FR")
        if chinese_var.get():
            selected_languages.append("ZH")

        if not selected_languages:
            show_warning('warning', 'warning_no_lang')
            enable_buttons()
            return

        for lang in selected_languages:
            if lang.split('-')[0].upper() == source_lang:
                show_warning('warning', 'same_language_warning')
                enable_buttons()
                return

        if glossary_preview.size() > 0:
            glossary_dict = load_glossary(glossary_file_path)
            if glossary_dict is None:
                enable_buttons()
                return
        else:
            glossary_dict = None

        if glossary_dict and not isinstance(glossary_dict, dict):
            enable_buttons()
            return

        total_steps = len(files) * len(selected_languages)
        completed = 0
        output_path = None
        progress_bar['value'] = 0
        progress_bar.grid()
        progress_label.grid()
        stop_button.config(state=tk.NORMAL)
        stop_button.grid()

        def update_progress(fraction):
            percentage = int(100 * (completed + fraction) / total_steps)
            progress_bar['value'] = percentage
            progress_label.config(text=translations[current_language]['progress'].format(percentage=percentage))

        try:
            update_progress(0)
            for file_path in files:
                for target_lang in selected_languages:
                    if stop_translation:
                        return

                    def send(items):
                        return request_batch(items, source_lang, target_lang, api_key, api_url, model, glossary_dict)

                    glossary_terms = [f'{a} => {b}' for a, b in (glossary_dict or {}).items()]
                    settings = [source_lang, target_lang, api_url, model, glossary_terms]
                    checkpoint = BatchCheckpoint(file_path, settings)
                    print(f'Source language: {source_lang}, target language: {target_lang}')
                    output_path = create_idml_zip(file_path, target_lang, send, update_progress, checkpoint)
                    if output_path is None:
                        return
                    completed += 1
                    update_progress(0)
            if output_path and not stop_translation:
                os.startfile(os.path.dirname(output_path))
        except (OSError, ValueError, zipfile.BadZipFile, ET.ParseError) as exc:
            if not stop_translation:
                show_error('error', 'error_translation', error=str(exc))
        finally:
            progress_bar.grid_remove()
            progress_label.grid_remove()
            stop_button.grid_remove()
            enable_buttons()

    disable_buttons()
    translation_thread = threading.Thread(target=run_translation)
    translation_thread.start()

def translate_stories(archive, send, report_progress, checkpoint):
    stories = [entry for entry in archive.infolist()
               if entry.filename.startswith('Stories/') and entry.filename.endswith('.xml')]
    if not stories:
        raise ValueError('No Stories XML files found in this IDML file.')

    items = []
    nodes = {}
    modified = {}
    for entry in stories:
        if stop_translation:
            return {}
        parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True, insert_pis=True))
        story = ET.fromstring(archive.read(entry), parser=parser)
        for node in story.iter():
            if not isinstance(node.tag, str) or node.tag.rsplit('}', 1)[-1] != 'Content':
                continue
            if not node.text or not node.text.strip():
                continue
            text = node.text.strip()
            leading = node.text[:len(node.text) - len(node.text.lstrip())]
            trailing = node.text[len(node.text.rstrip()):]
            item_id = len(items) + 1
            items.append({'id': item_id, 'text': text})
            nodes[item_id] = (node, leading, trailing)
            modified[entry] = story

    batches = list(group_items(items))
    for index, batch in enumerate(batches, start=1):
        if stop_translation:
            return {}
        print(f'Translating batch {index}/{len(batches)} ({len(batch)} text items)')
        results = checkpoint.translate(index, batch, send, lambda: stop_translation)
        if stop_translation:
            return {}
        for item_id, text in results.items():
            node, leading, trailing = nodes[item_id]
            node.text = leading + text + trailing
        report_progress(0.95 * index / len(batches))
    return modified


def create_idml_zip(source_file, target_lang, send, report_progress, checkpoint):
    with ZipFile(source_file) as archive:
        modified = translate_stories(archive, send, report_progress, checkpoint)
        if stop_translation:
            return None

        now = datetime.datetime.now()
        output_dir = os.path.join(os.path.dirname(source_file), 'Traduction',
                                  now.strftime('%Y'), now.strftime('%B'), now.strftime('%d'))
        os.makedirs(output_dir, exist_ok=True)
        base_name = os.path.splitext(os.path.basename(source_file))[0]
        timestamp = now.strftime('%Hh%Mm%Ss_%f')
        output_path = os.path.join(output_dir, f'{base_name}_{target_lang}_{timestamp}.idml')
        with tempfile.NamedTemporaryFile(dir=output_dir, suffix='.tmp', delete=False) as temp:
            temp_path = temp.name
        try:
            with ZipFile(temp_path, 'w') as output:
                output.comment = archive.comment
                for entry in archive.infolist():
                    if stop_translation:
                        return None
                    if entry in modified:
                        xml = ET.tostring(modified[entry], encoding='UTF-8', xml_declaration=True)
                        output.writestr(copy(entry), xml)
                    else:
                        large = entry.file_size >= zipfile.ZIP64_LIMIT
                        with archive.open(entry) as src, output.open(copy(entry), 'w', force_zip64=large) as dst:
                            shutil.copyfileobj(src, dst)
            if stop_translation:
                return None
            os.replace(temp_path, output_path)
            checkpoint.clear()
            return output_path
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)


# Main GUI setup
root = tk.Tk()
root.title(translations[current_language]['title'])
icon_path = os.path.join(os.path.dirname(__file__), "img/Logo.ico")
if os.path.exists(icon_path):
    root.iconbitmap(icon_path)

style = ttk.Style()
style.configure("TLabel", font=("Arial", 10), padding=5)
style.configure("TEntry", padding=5)
style.configure("TButton", font=("Arial", 10), padding=5)
style.configure("TCheckbutton", font=("Arial", 10), padding=5)

main_frame = ttk.Frame(root, padding="10 10 10 10")
main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

dir_path_label = ttk.Label(main_frame, text=translations[current_language]['dir_path'])
dir_path_label.grid(row=1, column=0, padx=10, pady=10, sticky='e')
file_path_entry = ttk.Entry(main_frame, width=60)
file_path_entry.grid(row=1, column=1, padx=10, pady=10)
browse_dir_button = ttk.Button(main_frame, text=translations[current_language]['browse_dir'], command=browse_directory)
browse_dir_button.grid(row=1, column=2, padx=10, pady=10)

source_lang_label = ttk.Label(main_frame, text=translations[current_language]['source_lang'])
source_lang_label.grid(row=2, column=0, padx=10, pady=10, sticky='e')
source_lang_var = tk.StringVar(value='EN')
source_lang_menu = ttk.Combobox(main_frame, textvariable=source_lang_var, values=translations[current_language]['languages'], state='readonly')
source_lang_menu.grid(row=2, column=1, padx=10, pady=10, sticky='w')

langs_selected_label = ttk.Label(main_frame, text=translations[current_language]['langs_selected'])
langs_selected_label.grid(row=3, column=0, padx=10, pady=10, sticky='e')

english_var = tk.BooleanVar()
german_var = tk.BooleanVar()
spanish_var = tk.BooleanVar()
french_var = tk.BooleanVar()
chinese_var = tk.BooleanVar()

target_languages_frame = ttk.Frame(main_frame)
target_languages_frame.grid(row=3, column=1, padx=10, sticky='w')

english_checkbutton = ttk.Checkbutton(target_languages_frame, text=translations[current_language]['english'], variable=english_var)
english_checkbutton.grid(row=0, column=0, padx=(0, 12), sticky='w')
german_checkbutton = ttk.Checkbutton(target_languages_frame, text=translations[current_language]['german'], variable=german_var)
german_checkbutton.grid(row=0, column=1, padx=(0, 12), sticky='w')
spanish_checkbutton = ttk.Checkbutton(target_languages_frame, text=translations[current_language]['spanish'], variable=spanish_var)
spanish_checkbutton.grid(row=0, column=2, sticky='w')
french_checkbutton = ttk.Checkbutton(target_languages_frame, text=translations[current_language]['french'], variable=french_var)
french_checkbutton.grid(row=1, column=0, padx=(0, 12), sticky='w')
chinese_checkbutton = ttk.Checkbutton(target_languages_frame, text=translations[current_language]['chinese'], variable=chinese_var)
chinese_checkbutton.grid(row=1, column=1, columnspan=2, sticky='w')

show_image_path = os.path.join(os.path.dirname(__file__), "img/show.png")
hide_image_path = os.path.join(os.path.dirname(__file__), "img/hide.png")
show_image = ImageTk.PhotoImage(Image.open(show_image_path))
hide_image = ImageTk.PhotoImage(Image.open(hide_image_path))

entry_frame = ttk.Frame(main_frame)
entry_frame.grid(row=5, column=1, padx=10, pady=10, sticky='ew')

api_key_label = ttk.Label(main_frame, text=translations[current_language]['api_key'])
api_key_label.grid(row=5, column=0, padx=10, pady=10, sticky='e')
api_key_entry = ttk.Entry(entry_frame, width=40, show='*')
api_key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
toggle_button = tk.Button(entry_frame, image=show_image, command=toggle_api_key_visibility, bd=0, highlightthickness=0, relief='flat')
toggle_button.pack(side=tk.RIGHT)
api_config = load_api_config()
api_key_entry.insert(0, api_config.get('api_key', load_api_key()))
main_frame.grid_columnconfigure(1, weight=1)

api_url_label = ttk.Label(main_frame, text='API URL:')
api_url_label.grid(row=6, column=0, padx=10, pady=5, sticky='e')
api_url_entry = ttk.Entry(main_frame, width=60)
api_url_entry.grid(row=6, column=1, padx=10, pady=5, sticky='ew')
api_url_entry.insert(0, api_config.get('base_url', 'https://api.openai.com/v1'))
model_label = ttk.Label(main_frame, text='Model:')
model_label.grid(row=7, column=0, padx=10, pady=5, sticky='e')
model_entry = ttk.Entry(main_frame, width=60)
model_entry.grid(row=7, column=1, padx=10, pady=5, sticky='ew')
model_entry.insert(0, api_config.get('model', 'gpt-4o-mini'))

save_key_button = ttk.Button(main_frame, text=translations[current_language]['save_key'], command=on_save_key)
save_key_button.grid(row=5, column=2, padx=10, pady=10)

glossary_label = ttk.Label(main_frame, text=translations[current_language]['glossary'])
glossary_label.grid(row=8, column=0, padx=10, pady=10, sticky='e')
glossary_button = ttk.Button(main_frame,  text=translations[current_language]['browse_glossary'], command=on_glossary_select)
glossary_button.grid(row=8, column=2, padx=10, pady=10, sticky='w')
glossary_preview = tk.Listbox(main_frame, height=4, width=65)
glossary_preview.grid(row=8, column=1, padx=10, pady=10)

translate_button = ttk.Button(main_frame, text=translations[current_language]['translate'], command=on_translate)
translate_button.grid(row=9, columnspan=3, pady=20)

fr_image_path = os.path.join(os.path.dirname(__file__), "img/fr.png")
en_image_path = os.path.join(os.path.dirname(__file__), "img/USA.png")

fr_image = ImageTk.PhotoImage(Image.open(fr_image_path))
en_image = ImageTk.PhotoImage(Image.open(en_image_path))

small_size = (30, 20)
fr_image = ImageTk.PhotoImage(Image.open(fr_image_path).resize(small_size, Image.LANCZOS))
en_image = ImageTk.PhotoImage(Image.open(en_image_path).resize(small_size, Image.LANCZOS))

button_frame = ttk.Frame(main_frame)
button_frame.grid(row=0, column=0, padx=0, pady=0, sticky='nw')

fr = tk.Button(button_frame, image=fr_image, command=on_fr_click, bd=0, highlightthickness=0, relief='flat')
fr.pack(side=tk.LEFT, padx=(0, 1))
en = tk.Button(button_frame, image=en_image, command=on_en_click, bd=0, highlightthickness=0, relief='flat')
en.pack(side=tk.LEFT, padx=(1, 0))

progress_label = ttk.Label(main_frame, text=translations[current_language]['progress'].format(percentage=0))
progress_label.grid(row=10, columnspan=3, pady=5)
progress_label.grid_remove()

progress_bar = ttk.Progressbar(main_frame, orient='horizontal', length=300, mode='determinate')
progress_bar.grid(row=11, columnspan=3, pady=20)
progress_bar.grid_remove()

stop_button = ttk.Button(main_frame, text=translations[current_language]['stop'], command=on_stop)
stop_button.grid(row=12, columnspan=3, pady=5)
stop_button.grid_remove()

root.mainloop()
