import os
# 通过 pip install volcengine-python-sdk[ark] 安装方舟SDK
from volcenginesdkarkruntime import Ark
import base64

# 电脑 GUI 任务场景的提示词模板
COMPUTER_USE_DOUBAO = '''You are a GUI agent. You are given a task and your action history, with screenshots. You need to perform the next action to complete the task.

## Output Format
```
Thought: ...
Action: ...
```

## Action Space
click(point='<point>x1 y1</point>')
left_double(point='<point>x1 y1</point>')
right_single(point='<point>x1 y1</point>')
drag(start_point='<point>x1 y1</point>', end_point='<point>x2 y2</point>')
hotkey(key='ctrl c') # Split keys with a space and use lowercase. Also, do not use more than 3 keys in one hotkey action.
type(content='xxx') # Use escape characters \\', \\\", and \\n in content part to ensure we can parse the content in normal python string format. If you want to submit your input, use \\n at the end of content. 
scroll(point='<point>x1 y1</point>', direction='down or up or right or left') # Show more information on the `direction` side.
wait() #Sleep for 5s and take a screenshot to check for any changes.
finished(content='xxx') # Use escape characters \\', \\", and \\n in content part to ensure we can parse the content in normal python string format.

## Note
- Use {language} in `Thought` part.
- Write a small plan and finally summarize your next action (with its target element) in one sentence in `Thought` part.

## User Instruction
{instruction}
'''

# 初始化Ark客户端，从环境变量中读取您的API Key
client = Ark(
    api_key=os.getenv('ARK_API_KEY'),
    )

# 图片转 Base64 工具函数
def encode_image(image_path):
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode('utf-8')
    


instruction = "Could you help me click the file icon on the left side of the window?"
language = "Chinese"
system_prompt = COMPUTER_USE_DOUBAO.format(instruction=instruction, language=language)

# 编码目标截图
image_path = "image.png"
image_format = image_path.split('.')[-1]  # 提取图片格式（如png）
base64_image = encode_image(image_path)

# 构造messages（用户角色，包含文本提示和图片）
messages = [
    {
        "role": "user",
        "content": system_prompt
    },
    {
        "role": "user",
        "content": [
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/{image_format};base64,{base64_image}"
                }
            }
        ]
    }
]


def inference(messages):
    response = client.chat.completions.create(
        # 按需替换 model id
        model="doubao-1-5-ui-tars-250428",
        messages=messages,
        temperature=0.0,  # 固定温度保证输出稳定
        stream=True       # 流式获取响应（可选）
    )
    # 流式响应拼接
    full_response = ""
    for chunk in response:
        if chunk.choices[0].delta.content:
            full_response += chunk.choices[0].delta.content
    return full_response

response = inference(messages)
print(response)


from PIL import Image, ImageDraw
import matplotlib.pyplot as plt
import re

image = Image.open(image_path)
original_width, original_height = image.size
# 解析坐标（示例：提取action中的坐标）
match = re.search(r'<point>(\d+)\s+(\d+)</point>', response)
if match:
    x = int(int(match.group(1))/1000*original_width)  # 提取第一个数字并转为绝对坐标
    y = int(int(match.group(2))/1000*original_height)  # 提取第二个数字并转为绝对坐标
    image_width, image_height = x, y

    action_point = (x, y)    # 生成整数元组
else:
    raise ValueError(f"Failed to parse coordinates from response. Raw response: {response}")

print(action_point)  # 应输出类似(450, 416)的整数元组
# 在原图上标记动作位置
# image = Image.open(image_path)
# draw = ImageDraw.Draw(image)
# draw.ellipse((action_point[0]-5, action_point[1]-5, action_point[0]+5, action_point[1]+5), fill="red")


# 展示标记后的图片
# plt.imshow(image)
# plt.axis("off")
# plt.show()


import pyautogui
from ui_tars.action_parser import parse_action_to_structure_output, parsing_response_to_pyautogui_code

# 解析模型输出为坐标字典
parsed_dict = parse_action_to_structure_output(response, 1, origin_resized_height=original_height, origin_resized_width=original_width, model_type="doubao")
print(parsed_dict)
# 转换为PyAutoGUI可执行代码
py_code = parsing_response_to_pyautogui_code(parsed_dict, original_height, original_width)
print(py_code)  # 输出：pyautogui.click(x=450, y=417)
exec(py_code)
