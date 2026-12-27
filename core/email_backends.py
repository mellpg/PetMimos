from django.core.mail.backends.console import EmailBackend


class DecodedConsoleEmailBackend(EmailBackend):
    def write_message(self, message):
        mime_message = message.message()
        payload = mime_message.get_payload(decode=True)
        charset = (
            mime_message.get_charset().get_output_charset()
            if mime_message.get_charset()
            else "utf-8"
        )
        body = payload.decode(charset)

        self.stream.write(f"Subject: {message.subject}\n")
        self.stream.write(f"From: {message.from_email}\n")
        self.stream.write(f"To: {', '.join(message.to)}\n")
        self.stream.write("\n")
        self.stream.write(body)
        self.stream.write("\n")
        self.stream.write("-" * 79)
        self.stream.write("\n")
