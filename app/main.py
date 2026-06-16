import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import auth, vendors, banking, invoices

app = FastAPI(
    title="VendorPay",
    version="1.0.0",
    root_path=os.getenv("ROOT_PATH", ""),
)

origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,     prefix="/api/auth",     tags=["Auth"])
app.include_router(vendors.router,  prefix="/api/vendors",  tags=["Vendors"])
app.include_router(banking.router,  prefix="/api/banking",  tags=["Banking"])
app.include_router(invoices.router, prefix="/api/invoices", tags=["Invoices"])


@app.get("/")
def root():
    return {"message": "VendorPay API is running"}
