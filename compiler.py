import sys

class Lexer:
    def __init__(self, code):
        self.code = code
        self.pos = 0

    def next_token(self):
        while self.pos < len(self.code):
            char = self.code[self.pos]
            if char.isspace():
                self.pos += 1
                continue

            # Keywords / Identifiers
            if char.isalpha():
                start = self.pos
                while self.pos < len(self.code) and self.code[self.pos].isalnum():
                    self.pos += 1
                word = self.code[start:self.pos]
                return ("KEYWORD", word)

            # Strings
            if char == '"':
                self.pos += 1
                start = self.pos
                while self.pos < len(self.code) and self.code[self.pos] != '"':
                    self.pos += 1
                val = self.code[start:self.pos]
                self.pos += 1 
                return ("STRING", val)

            # Integers
            if char.isdigit():
                start = self.pos
                while self.pos < len(self.code) and self.code[self.pos].isdigit():
                    self.pos += 1
                return ("INT", self.code[start:self.pos])

            # Punctuation & Semicolon
            if char in "();":
                self.pos += 1
                return ("SEMI" if char == ";" else "PUNCT", char)

            raise SyntaxError(f"Unexpected character: {char}")
        return ("EOF", None)

class Compiler:
    def __init__(self, lexer):
        self.lexer = lexer
        self.data_section = [".data\n"]
        self.text_section = [".text\n", ".global _start\n", "_start:\n"]
        self.string_count = 0
        
        # Dispatch table for easy expansion
        self.handlers = {
            "print": self.gen_print,
            "exit": self.gen_exit
        }

    def compile(self):
        token_type, value = self.lexer.next_token()

        while token_type != "EOF":
            if token_type == "KEYWORD":
                if value in self.handlers:
                    # Execute the specific generator for this keyword
                    self.handlers[value]()
                    
                    # Enforce Semicolon after every function call
                    t, v = self.lexer.next_token()
                    if t != "SEMI":
                        raise SyntaxError(f"Expected ';' after {value}, got {v}")
                else:
                    raise NameError(f"Unknown function: {value}")
            
            token_type, value = self.lexer.next_token()

        return "".join(self.data_section) + "\n" + "".join(self.text_section)

    def expect(self, expected_type):
        """Helper to consume a token or crash if it's the wrong type."""
        t, v = self.lexer.next_token()
        if t != expected_type:
            raise SyntaxError(f"Expected {expected_type}, got {t} ({v})")
        return v

    # --- Assembly Generators ---

    def gen_print(self):
        self.expect("PUNCT") # (
        string_val = self.expect("STRING")
        self.expect("PUNCT") # )

        label = f"str_{self.string_count}"
        self.string_count += 1
        
        # Define the string in data
        self.data_section.append(f'{label}: .ascii "{string_val}\\n"\n')
        
        # ARM64 Write logic (Linux)
        self.text_section.append(f"    mov x0, #1\n")
        self.text_section.append(f"    adrp x1, {label}@PAGE\n")
        self.text_section.append(f"    add x1, x1, {label}@PAGEOFF\n")
        self.text_section.append(f"    mov x2, #{len(string_val) + 1}\n")
        self.text_section.append(f"    mov x8, #64\n")
        self.text_section.append(f"    svc #0\n")

    def gen_exit(self):
        self.expect("PUNCT") # (
        exit_code = self.expect("INT")
        self.expect("PUNCT") # )

        # ARM64 Exit logic (Linux)
        self.text_section.append(f"    mov x0, #{exit_code}\n")
        self.text_section.append(f"    mov x8, #93\n")
        self.text_section.append(f"    svc #0\n")

# --- Run Command ---
if __name__ == "__main__":
    # Example usage: python compiler.py program.txt
    if len(sys.argv) < 2:
        print("Provide a source file.")
        sys.exit(1)

    with open(sys.argv[1], "r") as f:
        src = f.read()

    c = Compiler(Lexer(src))
    with open("output.s", "w") as f:
        f.write(c.compile())
