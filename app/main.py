import argparse
import os
import sys
import json
import subprocess

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    messages=[{"role": "user", "content": args.p}]


    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages = messages,
            tools=[
                {
                  "type": "function",
                  "function": {
                    "name": "Read",
                    "description": "Read and return the contents of a file",
                    "parameters": {
                      "type": "object",
                      "properties": {
                        "file_path": {
                          "type": "string",
                          "description": "The path to the file to read"
                        }
                      },
                      "required": ["file_path"]
                    }
                  }
                },
                {
                  "type": "function",
                  "function": {
                    "name": "Write",
                    "description": "Write content to a file",
                    "parameters": {
                      "type": "object",
                      "required": ["file_path", "content"],
                      "properties": {
                        "file_path": {
                          "type": "string",
                          "description": "The path of the file to write to"
                        },
                        "content": {
                          "type": "string",
                          "description": "The content to write to the file"
                        }
                      }
                    }
                  }
                },
                {
                  "type": "function",
                  "function": {
                    "name": "Bash",
                    "description": "Execute a shell command",
                    "parameters": {
                      "type": "object",
                      "required": ["command"],
                      "properties": {
                        "command": {
                          "type": "string",
                          "description": "The command to execute"
                        }
                      }
                    }
                  }
                }

            ],
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        # You can use print statements as follows for debugging, they'll be visible when running tests.
        print("Logs from your program will appear here!", file=sys.stderr)

        # TODO: Uncomment the following line to pass the first stage
        message = chat.choices[0].message
        messages.append(message)

        if message.tool_calls:
            for cl in message.tool_calls:
                tool_call = cl # message.tool_calls[0]
                func_name = tool_call.function.name
                args = json.loads(tool_call.function.arguments)

                if func_name == "Read":
                    file_path = args["file_path"]
                    with open(file_path, "r") as f:
                        content = f.read()
                    messages.append({
                        "role":"tool",
                        "tool_call_id":cl.id,
                        "content":content
                        })

                if func_name == "Write":
                    file_path = args["file_path"]
                    cntnt = args["content"]
                    os.makedirs(os.path.dirname(file_path), exist_ok=True)
                    with open(file_path, "w") as f:
                        f.write(cntnt)
                    messages.append({
                        "role":"tool",
                        "tool_call_id":cl.id,
                        "content":cntnt
                        })

                if func_name == "Bash":
                    file_path = args["file_path"]
                    cmd = args["command"]
                    result = subprocess.run([cmd], capture_output=True, text=True)
                    if result.stdout:
                        messages.append({
                            "role":"tool",
                            "tool_call_id":cl.id,
                            "content":result.stdout
                            })
                    else:
                        messages.append({
                            "role":"tool",
                            "tool_call_id":c1.id,
                            "content":result.stderr
                            })
            continue
        
        # NORMAL LLM RESPONSE (YY2 case)
        if message.content is not None:
            print(message.content)
        break

    # print(chat.choices[0].message.content)


if __name__ == "__main__":
    main()
