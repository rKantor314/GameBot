# GameBot
#### Video Demo:  <https://youtu.be/_LOhChQ0uS4>

## Description:
A Python automation bot that uses OpenCV template matching to detect UI elements and automate mouse interactions in games with static menus.
The GameBot supports cropped PNGs with transparent pixels (uses a mask), for cases, where background is inconsistent and needs to be ignored. For efficiency reasons the bot scales down the resolution of the screenshots which can be adjusted in the config file.  
The current version of the GameBot supports only mouse clicks but the idea is that other actions like keyboard inputs could be easily implemented as well.  
The GameBot still has areas that could be optimised. For example it takes screenshots of the whole screen instead of just the game window which slightly impacts the performance. The GameBot also doesn't establish what matching method it will use before running, making it inefficient in situations where it has to repeat the same thing over and over etc.  

## Source files
- `main.py`  -  python code for the whole bot
- `config.json`  -  logic the bot should use
- `templates dictionary`  -  all the screenshot templates it should use
- `requirements.txt`  -  software dependencies  

## Features

- Detects UI elements using OpenCV template matching.
- Automates mouse clicks at detected locations.
- Support for transparent PNG templates.
- Support for multiple states of action.
- Configuration via JSON file for easy customization.

## Installation

```bash
git clone git@github.com:rKantor314/GameBot.git
cd gamebot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage

Adjust config.json according to requirements.

1. Activate the virtual environment:
   ```
   source venv/bin/activate
   ```

2. Ensure the controlled game is running and visible on screen

3. Run the bot:
   ```
   python3 main.py
   ```

The bot will start the state machine loop. Press Ctrl+C to stop.

## Configuration

### Templates Folder

Place PNG templates of UI elements in the `templates/` folder. Transparent PNGs are supported for non-rectangular shapes (alpha channel masks are used for accurate matching). These are cropped screenshots of buttons or menu items (e.g., `start_button.png`). Keep them small for better performance.

### Config File

The `config.json` file defines the states.  
A state can:

- Wait for a template image and perform an action (e.g., click).
- Do a delay.

Example `config.json`:

```json
{
    "downscale_factor": 0.5,
    "max_iterations": 50,
    "states": {
        "wait_for_start": {
            "template": "templates/start_button.png",
            "action": "click",
            "delay_after_action": 2.0,
            "next": "wait_for_menu"
        },
        "wait_for_menu": {
            "template": "templates/menu_option.png",
            "action": "click",
            "delay_after_action": 1.0,
            "next": "wait_for_start"
        },
        "delay_state": {
            "delay": 5.0,
            "next": "some_other_state"
        }
    }
}
```

| Config item | Description |
| ----------- | ----------- |
| `downscale_factor` | Factor to downscale screenshots for better performance (default: 1.0, no downscaling). Use values < 1.0 to reduce resolution. |  
| `max_iterations` | Maximum number of loop iterations before stopping (default: 50). |  
| `template`| Path to PNG in `templates/`.|
| `action` | Action performed in a state. Currently "click" (clicks center of detected image). |
| `delay_after_action` | Delay performed after action in seconds. |
| `next` | Next state to transition to. |
| `delay` | Used for no-action states in seconds. |

The bot loops until max_iterations or interrupted.

## Notes

- Bot takes full-screen screenshots, so ensure the game window is visible.
- The template is recommended to be a screenshot
- The bot supports transparent pixels in PNGs (if the background is inconsistent the template can be cropped)

## Requirements

- Python 3.x
- opencv-python
- pyautogui
- json (built-in)
- A graphical desktop environment (X11) - will not work in headless terminals or SSH without X forwarding
