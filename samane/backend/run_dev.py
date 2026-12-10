"""اجرای سرور در حالت توسعه (روی سیستم دارای پایتون)."""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8800, reload=False)
