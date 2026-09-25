#!/usr/bin/env python

import sys

def archive_archive (
        file_name: str,
        action: int | str = "read",
        content: str = ""
)-> tuple[bool, str]:
    try:
        if action == "read":
            with open(file_name, "r") as f:
                return (True, f.read())
        elif action == "write":
            with open(file_name, "w") as f:
                f.write(content)
            return (True, "Content successfully written to file")
        else:
            return (False, "Invalid action specified")
    except Exception as e:
        return (False, str(e))

def main():

    print("==========0 0 0============")

    result = archive_archive("Readme.md", "read")

    print(result)

if __name__ == "__main__":
    main()
