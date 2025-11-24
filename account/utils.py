from kavenegar import KavenegarAPI, APIException, HTTPException


KAVENEGAR_API_KEY = "3659456B496B694F5861317A516C343262306379365157686A4D6146422F63346D317968696E4E654144673D"
KAVENEGAR_SENDER = "2000660110"


def send_otp(phone_number, code):
    try:
        api = KavenegarAPI(KAVENEGAR_API_KEY)
        params = {
            "sender": KAVENEGAR_SENDER,
            "receptor": phone_number,
            "message": f"کد تایید شما: {code}",
        }
        api.sms_send(params)
        return True
    except (APIException, HTTPException):
        return False


