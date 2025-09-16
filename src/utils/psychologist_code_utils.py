import secrets

class PsychologistCodeGenerator:
    UPPER = 'ACDEFGHJKLMNPQRSTUVWXYZ'  # Removed B, I, O for clarity
    DIGITS = '23456789'  # Removed 0, 1 for clarity
    SEPARATORS = '!@#$%^&*'
    
    @classmethod
    def generate_secure_code(cls):
        """Generate a secure code in format XXXX-XXXX-XXXX"""
        chars = cls.UPPER + cls.DIGITS
        part1 = ''.join(secrets.choice(chars) for _ in range(4))
        part2 = ''.join(secrets.choice(chars) for _ in range(4))
        part3 = ''.join(secrets.choice(chars) for _ in range(4))
        separator = secrets.choice(cls.SEPARATORS)
        return f"{part1}{separator}{part2}{separator}{part3}"
    
    @classmethod
    def generate_batch_codes(cls, count=100):
        """Generate multiple unique codes"""
        codes = set()
        while len(codes) < count:
            codes.add(cls.generate_secure_code())
        
        # Return just the codes without expiration
        return [{'code': code} for code in codes]
