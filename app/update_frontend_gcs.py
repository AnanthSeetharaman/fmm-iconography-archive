with open('frontend/app.js', 'r', encoding='utf-8') as f:
    content = f.read()
new_content = content.replace('/storage/images/', 'https://storage.googleapis.com/fmm-iconography-media/images/')
with open('frontend/app.js', 'w', encoding='utf-8') as f:
    f.write(new_content)

with open('frontend/index.html', 'r', encoding='utf-8') as f:
    content = f.read()
new_content = content.replace('src="/storage/images/', 'src="https://storage.googleapis.com/fmm-iconography-media/images/')
with open('frontend/index.html', 'w', encoding='utf-8') as f:
    f.write(new_content)

print('Updated frontend image references to GCS successfully!')
