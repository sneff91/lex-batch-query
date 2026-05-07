from pathlib import Path
import os
import configparser
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import threading
import csv
import uuid
import time
import json
from concurrent.futures import ThreadPoolExecutor, wait
import boto3


VERSION = '0.1.0'

class MainApplication:
    '''Custom class for Tkinter root UI. Takes tk.Tk object, then defines UI features'''
    def __init__(self, root):
        # Load config .ini file and settings/Lex bot info
        app_path = Path(__file__).resolve().parent
        config_file = app_path / 'config.ini'
        config = configparser.ConfigParser(interpolation=None)
        config.read(config_file)
        self.file_input_path = os.path.expandvars(config.get('settings', 'FILE_INPUT_PATH', fallback=app_path))
        self.file_output_path = os.path.expandvars(config.get('settings', 'FILE_OUTPUT_PATH', fallback=app_path))
        self.include_query_time = config.getboolean('settings', 'INCLUDE_QUERY_TIME', fallback=True)
        self.prefer_markdown = config.getboolean('settings', 'PREFER_MARKDOWN', fallback=False)
        self.include_qnabot_qid = config.getboolean('settings', 'INCLUDE_QNABOT_QID', fallback=False)
        self.include_session_id = config.getboolean('settings', 'INCLUDE_SESSION_ID', fallback=False)
        self.max_threads = config.getint('settings', 'MAX_THREADS', fallback=32)
        self.lexbots = {}
        for section in config.sections():
            if section.lower().startswith("lexbot"):
                lexbot_data = dict(config.items(section))
                lexbot_name = lexbot_data.get("name")
                self.lexbots[lexbot_name] = lexbot_data
        self.lexbot_names = list(self.lexbots.keys())

        # Basic UI parameters
        root.title("Lex Batch Query Testing")
        root.resizable(False, False)
        self.frame = tk.Frame(root).pack()

        # Dropdown to select Lex bot to use
        self.env = tk.StringVar(value=self.lexbot_names[0])
        self.env_label = tk.Label(self.frame, text="Select Lex bot:", font=('TkDefaultFont', 9, 'bold')).pack(anchor='w', padx=10, pady=(10,0))
        self.env_dropdown = ttk.Combobox(self.frame, textvariable=self.env, values=self.lexbot_names, state='readonly').pack(padx=20, pady=2, anchor='w')

        # 'Input file' features
        self.input_file = tk.StringVar()
        self.input_label = tk.Label(self.frame, text="Input File:", font=('TkDefaultFont', 9, 'bold')).pack(anchor='w', padx=10, pady=(10,0))
        self.input_field = tk.Entry(self.frame, textvariable=self.input_file, width=75).pack(padx=20, pady=2, anchor='w')
        self.input_browse_button = tk.Button(self.frame, text="Browse...", command=self.input_browse).pack(padx=20, pady=2, anchor='w')

        # 'Output file' features
        self.output_file = tk.StringVar()
        self.output_label = tk.Label(self.frame, text="Output File:", font=('TkDefaultFont', 9, 'bold')).pack(anchor='w', padx=10, pady=(10,0))
        self.output_field = tk.Entry(self.frame, textvariable=self.output_file, width=75).pack(padx=20, pady=2, anchor='w')
        self.output_button = tk.Button(self.frame, text="Browse...", command=self.output_browse).pack(padx=20, pady=2, anchor='w')

        # 'Run' button for main app logic
        self.run_button = tk.Button(self.frame, text="Run", command=self.run, width=10, height=2, font=('TkDefaultFont', 12, 'bold'), bg='lightsteelblue')
        self.run_button.pack()

        # Version label
        self.version_label = tk.Label(self.frame, text=f"Version {VERSION}", font=('TkDefaultFont', 8)).pack(anchor="e", padx=10)

        # List to populate
        self.data = []

    def input_browse(self):
        '''Prompts the user to browse for an input file of type CSV'''
        file_path = filedialog.askopenfilename(
            initialdir=self.file_input_path,
            title="Select Input File",
            filetypes=[("CSV (Comma delimited)", "*.csv")],
        )
        if file_path:
            self.input_file.set(file_path)

    def output_browse(self):
        '''Prompts the user to browse for an output file of type CSV'''
        file_path = filedialog.asksaveasfilename(
            initialdir=self.file_output_path,
            title="Save Output File",
            filetypes=[("CSV (Comma delimited)", "*.csv")]
        )
        if file_path:
            # Add '.csv' to the file name if not specified by the user
            if not file_path.lower().endswith('.csv'):
                file_path += '.csv'
            self.output_file.set(file_path)

    def load_queries(self):
        '''Loads the input CSV file and parses the queries from the document,
        adding them to the `data` variable'''
        with open(self.input_file.get(), mode='r', newline='', encoding='utf-8-sig') as input_file:
            reader = csv.DictReader(input_file)
            for query in reader:
                # Add a unique session attribute to the query and append it to the `data` list
                query['Session ID'] = f'batch-query-utility-{str(uuid.uuid4())}'
                self.data.append(query)

    def get_creds(self):
        '''Uses Cognito to obtain AWS credentials for Lex boto3 clients'''
        cognito_client = boto3.client('cognito-identity', region_name=self.region)
        identity_id = cognito_client.get_id(IdentityPoolId=self.identity_pool_id)['IdentityId']
        creds = cognito_client.get_credentials_for_identity(IdentityId=identity_id)['Credentials']
        self.access_key_id = creds['AccessKeyId']
        self.secret_key = creds['SecretKey']
        self.session_token = creds['SessionToken']

    def resolve_query(self, item):
        '''Creates a Lex boto3 client and resolve query, using a unique session ID'''
        lex_client = boto3.client(
            'lexv2-runtime',
            region_name=self.region,
            aws_access_key_id=self.access_key_id,
            aws_secret_access_key=self.secret_key,
            aws_session_token=self.session_token
        )
        start = time.perf_counter()
        response = lex_client.recognize_text(
        botId=self.bot_id,
        botAliasId=self.bot_alias_id,
        localeId=self.locale,
        sessionId=item['Session ID'],
        text=item['Query']
        )
        end = time.perf_counter()
        if self.include_query_time:
            item['Query Time'] = f'{round((end - start), ndigits=2)}s'
        if self.prefer_markdown:
            try:
                # Convert JSON string from response to dictionary format, and parse markdown response from it
                app_context = json.loads(response['sessionState']['sessionAttributes']['appContext'])
                item['Response'] = app_context['altMessages'].get('markdown', response['messages'][0]['content'])
            except KeyError:
                # Use plain text response as fallback
                item['Response'] = response['messages'][0]['content']
        else:
            item['Response'] = response['messages'][0]['content']
        if self.include_qnabot_qid:
            qnabot_qid = response['sessionState']['sessionAttributes'].get('qnabot_qid')
            item['Static QID'] = response['sessionState']['sessionAttributes'].get('qnabot_qid') if qnabot_qid else 'N/A'

    def save_query_results(self):
        '''Saves the query data to the output file specified'''
        # Obtain the list of headers from the data and move the response to the second column
        fieldnames = list(self.data[0].keys())
        if not self.include_session_id:
            fieldnames.remove('Session ID')
        fieldnames.insert(1, fieldnames.pop(fieldnames.index('Response')))
        # Save the remaining data to the output file
        with open(self.output_file.get(), mode='w', newline='', encoding='utf-8-sig') as output_file:
            writer = csv.DictWriter(output_file, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(self.data)

    def run(self):
        '''Contains main app logic, triggered by the 'Run' button.'''
        # Change "Run" button to "Running"
        self.run_button.config(text="Running...", state='disabled')
        self.run_button.update_idletasks()
        def task():
            '''Validate inputs, provision credentials, load queries, process queries,
            and save the results'''
            try:
                # Validate input and output files
                if not self.input_file.get():
                    self.run_button.after(0, lambda: messagebox.showerror("Error", "Please select an input file."))
                    return
                if not self.output_file.get():
                    self.run_button.after(0, lambda: messagebox.showerror("Error", "Please choose an output file."))
                    return
                if not self.output_file.get().lower().endswith('.csv'):
                    self.run_button.after(0, lambda: messagebox.showerror("Error", "Please enter a valid output file. Output file must be a "
                                                                          ".csv file."))
                    return
                if not os.path.exists(os.path.dirname(self.output_file.get())):
                    self.run_button.after(0, lambda: messagebox.showerror("Error", "The path to the chosen output file does not exist or you "
                                                                          "do not have access to it. Please choose a new output file."))
                    return

                # Set AWS service parameters based on Lex bot configuration
                self.region = self.lexbots[self.env.get()]['region']
                self.identity_pool_id = self.lexbots[self.env.get()]['identity_pool_id']
                self.bot_id = self.lexbots[self.env.get()]['bot_id']
                self.bot_alias_id = self.lexbots[self.env.get()]['bot_alias_id']
                self.locale = self.lexbots[self.env.get()]['locale']

                # Load queries from input file
                self.load_queries()

                # Provision credentials
                self.get_creds()

                # Multithread query resolution
                pool = ThreadPoolExecutor(self.max_threads)

                start = time.perf_counter()
                future_list = [pool.submit(self.resolve_query, item) for item in self.data]
                wait(future_list)
                end = time.perf_counter()
                self.run_time = round((end - start), ndigits=2)

                # Save query results to output file
                self.save_query_results()
                self.run_button.after(
                0, lambda: messagebox.showinfo("Done", f"Batch query complete.\n\nRun time is {self.run_time}s.")
                )
            except (FileNotFoundError,PermissionError, OSError) as e:
                error = str(e)
                if self.input_file.get() in error:
                    self.run_button.after(0, lambda: messagebox.showerror("Error", f"Invalid input file specified:\n\n{error}\n\nVerify that "
                                                                        "that filepath and filename are correct and you have read access."
                                                                        ))
                elif self.output_file.get() in error:
                    self.run_button.after(0, lambda: messagebox.showerror("Error", f"Error saving output file:\n\n{error}\n\nVerify that you "
                                                                        "have write access to this file and that it is not locked for editing."
                                                                        ))
                else:
                    self.run_button.after(0, lambda: messagebox.showerror("Error", f"An error occurred:\n\n{error}"))

            except Exception as e:
                # Catch-all error handling for unknown/unexpected errors
                error = str(e)
                self.run_button.after(0, lambda: messagebox.showerror("Error", f"An unexpected error occurred:\n\n{error}"))

            finally:
                # Clear query data and reset 'Run' button regardless of outcome
                self.data.clear()
                self.run_button.after(0, lambda: self.run_button.config(text="Run", state='normal'))

        # Start new background thread to prevent UI from becoming unresponsive
        threading.Thread(target=task, daemon=True).start()

def main():
    # Create new Tkinter UI root then instantiate new UI and run it
    root = tk.Tk()
    MainApplication(root)
    root.mainloop()

if __name__ == '__main__':
    main()
