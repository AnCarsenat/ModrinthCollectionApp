import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import requests
import json
import os
import threading
from urllib.parse import urlparse
import re

class ModrinthCollectionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Modrinth Collection Manager - API v3")
        self.root.geometry("1200x800")
        
        # Data storage
        self.collection_data = None
        self.filtered_mods = []
        self.mod_details = {}
        self.download_folder = ""
        
        # Create GUI
        self.create_widgets()
        
    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Instructions label
        instructions = ttk.Label(main_frame, 
            text="✅ Using official Modrinth API v3 for collections!\n" +
            "Enter a collection URL or ID below:",
            foreground="green")
        instructions.grid(row=0, column=0, columnspan=3, pady=5)
        
        # Collection input
        ttk.Label(main_frame, text="Collection ID or URL:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.collection_entry = ttk.Entry(main_frame, width=60)
        self.collection_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(5, 0), pady=5)
        self.collection_entry.insert(0, "https://modrinth.com/collection/5OBQuutT")
        
        ttk.Button(main_frame, text="Load Collection", command=self.load_collection).grid(row=1, column=2, padx=(5, 0), pady=5)
        
        # Filters frame
        filters_frame = ttk.LabelFrame(main_frame, text="Filters", padding="5")
        filters_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        filters_frame.columnconfigure((1, 3, 5), weight=1)
        
        # ModLoader filter
        ttk.Label(filters_frame, text="ModLoader:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.modloader_var = tk.StringVar()
        self.modloader_combo = ttk.Combobox(filters_frame, textvariable=self.modloader_var, 
                                          values=["Any", "forge", "fabric", "quilt", "neoforge", "modloader"])
        self.modloader_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        self.modloader_combo.set("Any")
        
        # Game version filter
        ttk.Label(filters_frame, text="Game Version:").grid(row=0, column=2, sticky=tk.W, padx=(0, 5))
        self.version_var = tk.StringVar()
        self.version_combo = ttk.Combobox(filters_frame, textvariable=self.version_var)
        self.version_combo.grid(row=0, column=3, sticky=(tk.W, tk.E), padx=(0, 10))
        self.version_combo.set("Any")
        
        # Environment filter
        ttk.Label(filters_frame, text="Environment:").grid(row=0, column=4, sticky=tk.W, padx=(0, 5))
        self.environment_var = tk.StringVar()
        self.environment_combo = ttk.Combobox(filters_frame, textvariable=self.environment_var,
                                            values=["Any", "client", "server", "both"])
        self.environment_combo.grid(row=0, column=5, sticky=(tk.W, tk.E))
        self.environment_combo.set("Any")
        
        # Apply filters button
        ttk.Button(filters_frame, text="Apply Filters", command=self.apply_filters).grid(row=1, column=0, columnspan=6, pady=10)
        
        # Mods list frame
        list_frame = ttk.LabelFrame(main_frame, text="Mods in Collection", padding="5")
        list_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        # Treeview for mods
        columns = ("name", "version", "modloader", "game_version", "environment", "downloads")
        self.mods_tree = ttk.Treeview(list_frame, columns=columns, show="tree headings", height=15)
        
        # Configure columns
        self.mods_tree.heading("#0", text="Select")
        self.mods_tree.heading("name", text="Mod Name")
        self.mods_tree.heading("version", text="Latest Version")
        self.mods_tree.heading("modloader", text="ModLoaders")
        self.mods_tree.heading("game_version", text="Game Versions")
        self.mods_tree.heading("environment", text="Environment")
        self.mods_tree.heading("downloads", text="Downloads")
        
        self.mods_tree.column("#0", width=50)
        self.mods_tree.column("name", width=250)
        self.mods_tree.column("version", width=150)
        self.mods_tree.column("modloader", width=120)
        self.mods_tree.column("game_version", width=120)
        self.mods_tree.column("environment", width=100)
        self.mods_tree.column("downloads", width=80)
        
        self.mods_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.mods_tree.yview)
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.mods_tree.configure(yscrollcommand=v_scrollbar.set)
        
        h_scrollbar = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL, command=self.mods_tree.xview)
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        self.mods_tree.configure(xscrollcommand=h_scrollbar.set)
        
        # Buttons frame
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.grid(row=4, column=0, columnspan=3, pady=10)
        
        ttk.Button(buttons_frame, text="Select All", command=self.select_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="Deselect All", command=self.deselect_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="Check Dependencies", command=self.check_dependencies).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="Choose Download Folder", command=self.choose_download_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="Download Selected", command=self.download_selected).pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.status_label = ttk.Label(main_frame, text="Ready - Enter a Modrinth collection URL or ID")
        self.status_label.grid(row=5, column=0, columnspan=3, pady=5)
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='determinate')
        self.progress.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
    def extract_collection_id(self, input_text):
        """Extract collection ID from URL or return the ID directly"""
        if "modrinth.com/collection/" in input_text:
            return input_text.split("/collection/")[-1].split("?")[0].split("/")[0]
        return input_text.strip()
    
    def make_api_request(self, url, headers=None):
        """Make API request with proper headers"""
        if headers is None:
            headers = {
                'User-Agent': 'ModrinthCollectionApp/1.0.0 (github.com/user/modrinth-collection-app)',
                'Accept': 'application/json'
            }
        
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return response.json()
    
    def load_collection(self):
        collection_input = self.collection_entry.get().strip()
        if not collection_input:
            messagebox.showerror("Error", "Please enter a collection ID or URL")
            return
            
        collection_id = self.extract_collection_id(collection_input)
        self.status_label.config(text="Loading collection via API v3...")
        
        # Run in thread to prevent GUI freezing
        thread = threading.Thread(target=self._load_collection_thread, args=(collection_id,))
        thread.daemon = True
        thread.start()
        
    def _load_collection_thread(self, collection_id):
        try:
            # Get collection data from Modrinth API v3
            collection_url = f"https://api.modrinth.com/v3/collection/{collection_id}"
            self.collection_data = self.make_api_request(collection_url)
            
            # Get project IDs from the collection
            project_ids = self.collection_data.get('projects', [])
            
            if not project_ids:
                self.root.after(0, lambda: messagebox.showwarning("Warning", "No projects found in this collection"))
                self.root.after(0, lambda: self.status_label.config(text="No projects found"))
                return
            
            # Get project details using batch API request
            self.mod_details = {}
            batch_size = 100
            
            for i in range(0, len(project_ids), batch_size):
                batch = project_ids[i:i+batch_size]
                
                # Use the official projects endpoint
                projects_url = "https://api.modrinth.com/v2/projects"
                params = {"ids": json.dumps(batch)}
                
                response = requests.get(projects_url, params=params, headers={
                    'User-Agent': 'ModrinthCollectionApp/1.0.0 (github.com/user/modrinth-collection-app)',
                    'Accept': 'application/json'
                }, timeout=30)
                response.raise_for_status()
                
                projects_data = response.json()
                for project in projects_data:
                    self.mod_details[project['id']] = project
            
            # Update GUI in main thread
            self.root.after(0, self._update_collection_ui)
            
        except requests.RequestException as e:
            error_msg = f"Failed to load collection: {str(e)}"
            if "404" in str(e):
                error_msg = "Collection not found. Please check the ID/URL."
            elif "403" in str(e):
                error_msg = "Collection is private or access denied."
            
            self.root.after(0, lambda: messagebox.showerror("Error", error_msg))
            self.root.after(0, lambda: self.status_label.config(text="Error loading collection"))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Unexpected error: {str(e)}"))
            self.root.after(0, lambda: self.status_label.config(text="Error loading collection"))
    
    def _update_collection_ui(self):
        if not self.collection_data:
            return
            
        # Update version combo with available versions
        all_versions = set()
        for mod_id in self.mod_details:
            mod = self.mod_details[mod_id]
            all_versions.update(mod.get('game_versions', []))
        
        # Sort versions properly (newest first)
        def version_key(version):
            try:
                parts = version.split('.')
                return [int(p) for p in parts]
            except:
                return [0]
        
        sorted_versions = ["Any"] + sorted(list(all_versions), key=version_key, reverse=True)
        self.version_combo['values'] = sorted_versions
        self.version_combo.set("Any")
        
        collection_title = self.collection_data.get('title', 'Unknown Collection')
        project_count = len(self.collection_data.get('projects', []))
        self.status_label.config(text=f"Loaded: {collection_title} ({project_count} projects)")
        self.apply_filters()
    
    def apply_filters(self):
        if not self.collection_data:
            return
            
        self.filtered_mods = []
        
        # Clear existing items
        for item in self.mods_tree.get_children():
            self.mods_tree.delete(item)
        
        modloader_filter = self.modloader_var.get()
        version_filter = self.version_var.get()
        environment_filter = self.environment_var.get()
        
        for project_id in self.collection_data.get('projects', []):
            if project_id not in self.mod_details:
                continue
                
            project = self.mod_details[project_id]
            
            # Apply filters
            if modloader_filter != "Any":
                if modloader_filter not in project.get('loaders', []):
                    continue
                    
            if version_filter != "Any":
                if version_filter not in project.get('game_versions', []):
                    continue
                    
            if environment_filter != "Any":
                client_side = project.get('client_side', 'unknown')
                server_side = project.get('server_side', 'unknown')
                
                if environment_filter == "client":
                    if client_side not in ['required', 'optional']:
                        continue
                elif environment_filter == "server":
                    if server_side not in ['required', 'optional']:
                        continue
                elif environment_filter == "both":
                    if not (client_side in ['required', 'optional'] and server_side in ['required', 'optional']):
                        continue
            
            # Add to filtered list
            self.filtered_mods.append({
                'id': project_id,
                'name': project['title'],
                'description': project['description'],
                'loaders': project.get('loaders', []),
                'game_versions': project.get('game_versions', []),
                'client_side': project.get('client_side', 'unknown'),
                'server_side': project.get('server_side', 'unknown'),
                'downloads': project.get('downloads', 0),
                'project_type': project.get('project_type', 'mod')
            })
            
            # Format versions display (show recent versions)
            game_versions = project.get('game_versions', [])
            if len(game_versions) > 3:
                versions_display = ', '.join(game_versions[-3:]) + f' (+{len(game_versions)-3} more)'
            else:
                versions_display = ', '.join(game_versions[-3:])
            
            # Add to tree
            item_id = self.mods_tree.insert("", "end", text="☐", values=(
                project['title'],
                "Latest",  # We'll get actual version info when downloading
                ', '.join(project.get('loaders', [])),
                versions_display,
                f"{project.get('client_side', 'unknown')}/{project.get('server_side', 'unknown')}",
                f"{project.get('downloads', 0):,}"
            ))
        
        # Bind click event for checkbox toggle
        self.mods_tree.bind("<Button-1>", self.toggle_selection)
        
        self.status_label.config(text=f"Showing {len(self.filtered_mods)} mods after filtering")
    
    def toggle_selection(self, event):
        region = self.mods_tree.identify("region", event.x, event.y)
        if region == "tree":
            item = self.mods_tree.identify_row(event.y)
            if item:
                current_text = self.mods_tree.item(item, "text")
                new_text = "☑" if current_text == "☐" else "☐"
                self.mods_tree.item(item, text=new_text)
    
    def select_all(self):
        for item in self.mods_tree.get_children():
            self.mods_tree.item(item, text="☑")
    
    def deselect_all(self):
        for item in self.mods_tree.get_children():
            self.mods_tree.item(item, text="☐")
    
    def get_selected_mods(self):
        selected = []
        for item in self.mods_tree.get_children():
            if self.mods_tree.item(item, "text") == "☑":
                mod_name = self.mods_tree.item(item, "values")[0]
                # Find mod by name in filtered_mods
                for mod in self.filtered_mods:
                    if mod['name'] == mod_name:
                        selected.append(mod)
                        break
        return selected
    
    def get_latest_version(self, mod_id, version_filter, loader_filter):
        """Get latest version that matches the filters"""
        try:
            versions_url = f"https://api.modrinth.com/v2/project/{mod_id}/version"
            versions = self.make_api_request(versions_url)
            
            if not versions:
                return None
            
            # Find the best version based on filters
            for version in versions:
                # Check game version compatibility
                if version_filter != "Any":
                    if version_filter not in version.get('game_versions', []):
                        continue
                
                # Check loader compatibility
                if loader_filter != "Any":
                    if loader_filter not in version.get('loaders', []):
                        continue
                
                return version
            
            # If no perfect match, return the latest version
            return versions[0] if versions else None
            
        except Exception as e:
            print(f"Error getting version for {mod_id}: {e}")
            return None
    
    def check_dependencies(self):
        selected_mods = self.get_selected_mods()
        if not selected_mods:
            messagebox.showinfo("Info", "No mods selected")
            return
        
        # Create dependency check window
        dep_window = tk.Toplevel(self.root)
        dep_window.title("Dependency Check")
        dep_window.geometry("700x500")
        
        text_widget = scrolledtext.ScrolledText(dep_window, wrap=tk.WORD, width=80, height=25)
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        text_widget.insert(tk.END, "DEPENDENCY CHECK RESULTS\n")
        text_widget.insert(tk.END, "=" * 50 + "\n\n")
        
        # Get current filter settings
        version_filter = self.version_var.get()
        loader_filter = self.modloader_var.get()
        
        # Start dependency check in thread
        thread = threading.Thread(target=self._check_dependencies_thread, 
                                args=(selected_mods, text_widget, version_filter, loader_filter))
        thread.daemon = True
        thread.start()
    
    def _check_dependencies_thread(self, selected_mods, text_widget, version_filter, loader_filter):
        selected_mod_ids = {mod['id'] for mod in selected_mods}
        selected_mod_names = {mod['name'].lower() for mod in selected_mods}
        missing_deps = []
        
        try:
            for mod in selected_mods:
                self.root.after(0, lambda m=mod: text_widget.insert(tk.END, f"Checking {m['name']}...\n"))
                
                # Get latest version that matches our filters
                latest_version = self.get_latest_version(mod['id'], version_filter, loader_filter)
                
                if latest_version:
                    dependencies = latest_version.get('dependencies', [])
                    
                    if dependencies:
                        mod_missing_deps = []
                        for dep in dependencies:
                            dep_type = dep.get('dependency_type', '')
                            dep_project_id = dep.get('project_id')
                            
                            if dep_type in ['required', 'embedded'] and dep_project_id:
                                if dep_project_id not in selected_mod_ids:
                                    # Get dependency name using official API
                                    try:
                                        dep_info = self.make_api_request(f"https://api.modrinth.com/v2/project/{dep_project_id}")
                                        dep_name = dep_info.get('title', dep_project_id)
                                        
                                        # Check if dependency is already selected by name
                                        if dep_name.lower() not in selected_mod_names:
                                            mod_missing_deps.append(dep_name)
                                            missing_deps.append(dep_name)
                                    except:
                                        mod_missing_deps.append(dep_project_id)
                                        missing_deps.append(dep_project_id)
                        
                        if mod_missing_deps:
                            self.root.after(0, lambda m=mod, deps=mod_missing_deps: 
                                text_widget.insert(tk.END, f"  ⚠️  {m['name']}: Missing {', '.join(deps)}\n\n"))
                        else:
                            self.root.after(0, lambda m=mod: 
                                text_widget.insert(tk.END, f"  ✅ {m['name']}: All dependencies satisfied\n\n"))
                    else:
                        self.root.after(0, lambda m=mod: 
                            text_widget.insert(tk.END, f"  ✅ {m['name']}: No dependencies\n\n"))
                else:
                    self.root.after(0, lambda m=mod: 
                        text_widget.insert(tk.END, f"  ⚠️  {m['name']}: Could not find compatible version\n\n"))
            
            if missing_deps:
                unique_missing = list(set(missing_deps))
                self.root.after(0, lambda: text_widget.insert(tk.END, 
                    f"\n⚠️  WARNING: {len(unique_missing)} unique dependencies missing:\n"))
                for dep in unique_missing:
                    self.root.after(0, lambda d=dep: text_widget.insert(tk.END, f"  - {d}\n"))
                self.root.after(0, lambda: text_widget.insert(tk.END, 
                    "\nConsider adding these mods to your selection.\n"))
            else:
                self.root.after(0, lambda: text_widget.insert(tk.END, "\n✅ All dependencies are satisfied!"))
                
        except Exception as e:
            self.root.after(0, lambda: text_widget.insert(tk.END, f"\nError checking dependencies: {str(e)}"))
    
    def choose_download_folder(self):
        folder = filedialog.askdirectory(title="Choose Download Folder")
        if folder:
            self.download_folder = folder
            self.status_label.config(text=f"Download folder: {os.path.basename(folder)}")
    
    def download_selected(self):
        selected_mods = self.get_selected_mods()
        if not selected_mods:
            messagebox.showinfo("Info", "No mods selected")
            return
        
        if not self.download_folder:
            self.download_folder = "mods"
            os.makedirs(self.download_folder, exist_ok=True)
            messagebox.showinfo("Info", f"No folder selected. Using default 'mods' folder.")
        
        # Get current filter settings for version matching
        version_filter = self.version_var.get()
        loader_filter = self.modloader_var.get()
        
        # Start download in thread
        thread = threading.Thread(target=self._download_thread, 
                                args=(selected_mods, version_filter, loader_filter))
        thread.daemon = True
        thread.start()
    
    def _download_thread(self, selected_mods, version_filter, loader_filter):
        try:
            self.root.after(0, lambda: self.progress.config(maximum=len(selected_mods), value=0))
            downloaded_count = 0
            failed_count = 0
            
            # Get existing mods to avoid duplicates
            existing_files = []
            if os.path.exists(self.download_folder):
                existing_files = os.listdir(self.download_folder)
            
            for i, mod in enumerate(selected_mods):
                self.root.after(0, lambda m=mod, idx=i: 
                    self.status_label.config(text=f"Downloading {m['name']}... ({idx+1}/{len(selected_mods)})"))
                
                try:
                    # Get the latest version that matches our filters
                    latest_version = self.get_latest_version(mod['id'], version_filter, loader_filter)
                    
                    if not latest_version:
                        print(f"No compatible version found for {mod['name']} with MC={version_filter}, Loader={loader_filter}")
                        failed_count += 1
                        continue
                    
                    # Find primary file to download
                    files = latest_version.get('files', [])
                    primary_file = None
                    
                    for file in files:
                        if file.get('primary', False):
                            primary_file = file
                            break
                    
                    if not primary_file and files:
                        primary_file = files[0]  # Use first file if no primary
                    
                    if not primary_file:
                        failed_count += 1
                        continue
                    
                    # Create filename with mod ID (like the original script)
                    original_filename = primary_file['filename']
                    filename_parts = original_filename.split(".")
                    filename_parts.insert(-1, mod['id'])
                    filename_with_id = ".".join(filename_parts)
                    
                    filepath = os.path.join(self.download_folder, filename_with_id)
                    
                    # Skip if file already exists
                    if os.path.exists(filepath):
                        print(f"Skipping {filename_with_id} - already exists")
                        downloaded_count += 1
                        self.root.after(0, lambda: self.progress.config(value=i + 1))
                        continue
                    
                    # Download the file
                    file_url = primary_file['url']
                    
                    print(f"Downloading: {original_filename} ({', '.join(latest_version.get('loaders', []))}) for MC {', '.join(latest_version.get('game_versions', []))}")
                    
                    response = requests.get(file_url, stream=True, headers={
                        'User-Agent': 'ModrinthCollectionApp/1.0.0 (github.com/user/modrinth-collection-app)'
                    }, timeout=60)
                    response.raise_for_status()
                    
                    with open(filepath, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                    
                    downloaded_count += 1
                    
                except Exception as e:
                    print(f"Failed to download {mod['name']}: {str(e)}")
                    failed_count += 1
                
                self.root.after(0, lambda: self.progress.config(value=i + 1))
            
            # Final status
            status_msg = f"Download complete! {downloaded_count} successful, {failed_count} failed"
            self.root.after(0, lambda: self.status_label.config(text=status_msg))
            
            if failed_count > 0:
                self.root.after(0, lambda: messagebox.showwarning("Download Complete", 
                    f"Downloaded {downloaded_count} mods to {self.download_folder}\n{failed_count} downloads failed (check console for details)"))
            else:
                self.root.after(0, lambda: messagebox.showinfo("Download Complete", 
                    f"Successfully downloaded all {downloaded_count} mods to {self.download_folder}"))
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Download failed: {str(e)}"))
            self.root.after(0, lambda: self.status_label.config(text="Download failed"))

if __name__ == "__main__":
    root = tk.Tk()
    app = ModrinthCollectionApp(root)
    root.mainloop()