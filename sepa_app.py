import csv
import xml.etree.ElementTree as ET
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox
import os
import matplotlib.pyplot as plt
import mplcursors

# ==== CONFIG ====
DEBTOR_NAME = "Your Company"
DEBTOR_IBAN = "NL00BANK0123456789"
DEBTOR_BIC = "ABNANL2A"
EXEC_DATE = datetime.today().strftime("%Y-%m-%d")


# ==== SEPA XML GENERATION ====
def generate_sepa_xml(csv_file):
    transactions = []
    total_amount = 0

    with open(csv_file, newline='', encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, start=1):
            amount = float(row["Amount"])
            total_amount += amount

            transactions.append({
                "id": f"TXN{i}",
                "name": row["Name"],
                "iban": row["IBAN"],
                "amount": amount
            })

    ns = "urn:iso:std:iso:20022:tech:xsd:pain.001.001.03"
    ET.register_namespace("", ns)

    Document = ET.Element(f"{{{ns}}}Document")
    CstmrCdtTrfInitn = ET.SubElement(Document, "CstmrCdtTrfInitn")

    # Group Header
    GrpHdr = ET.SubElement(CstmrCdtTrfInitn, "GrpHdr")
    ET.SubElement(GrpHdr, "MsgId").text = "MSG001"
    ET.SubElement(GrpHdr, "CreDtTm").text = datetime.now().isoformat()
    ET.SubElement(GrpHdr, "NbOfTxs").text = str(len(transactions))
    ET.SubElement(GrpHdr, "CtrlSum").text = f"{total_amount:.2f}"

    InitgPty = ET.SubElement(GrpHdr, "InitgPty")
    ET.SubElement(InitgPty, "Nm").text = DEBTOR_NAME

    # Payment Info
    PmtInf = ET.SubElement(CstmrCdtTrfInitn, "PmtInf")
    ET.SubElement(PmtInf, "PmtInfId").text = "PMT001"
    ET.SubElement(PmtInf, "PmtMtd").text = "TRF"
    ET.SubElement(PmtInf, "NbOfTxs").text = str(len(transactions))
    ET.SubElement(PmtInf, "CtrlSum").text = f"{total_amount:.2f}"

    PmtTpInf = ET.SubElement(PmtInf, "PmtTpInf")
    SvcLvl = ET.SubElement(PmtTpInf, "SvcLvl")
    ET.SubElement(SvcLvl, "Cd").text = "SEPA"

    ET.SubElement(PmtInf, "ReqdExctnDt").text = EXEC_DATE

    Dbtr = ET.SubElement(PmtInf, "Dbtr")
    ET.SubElement(Dbtr, "Nm").text = DEBTOR_NAME

    DbtrAcct = ET.SubElement(PmtInf, "DbtrAcct")
    Id = ET.SubElement(DbtrAcct, "Id")
    ET.SubElement(Id, "IBAN").text = DEBTOR_IBAN

    DbtrAgt = ET.SubElement(PmtInf, "DbtrAgt")
    FinInstnId = ET.SubElement(DbtrAgt, "FinInstnId")
    ET.SubElement(FinInstnId, "BIC").text = DEBTOR_BIC

    ET.SubElement(PmtInf, "ChrgBr").text = "SLEV"

    # Transactions
    for tx in transactions:
        CdtTrfTxInf = ET.SubElement(PmtInf, "CdtTrfTxInf")

        PmtId = ET.SubElement(CdtTrfTxInf, "PmtId")
        ET.SubElement(PmtId, "EndToEndId").text = tx["id"]

        Amt = ET.SubElement(CdtTrfTxInf, "Amt")
        InstdAmt = ET.SubElement(Amt, "InstdAmt", Ccy="EUR")
        InstdAmt.text = f"{tx['amount']:.2f}"

        Cdtr = ET.SubElement(CdtTrfTxInf, "Cdtr")
        ET.SubElement(Cdtr, "Nm").text = tx["name"]

        CdtrAcct = ET.SubElement(CdtTrfTxInf, "CdtrAcct")
        Id = ET.SubElement(CdtrAcct, "Id")
        ET.SubElement(Id, "IBAN").text = tx["iban"]

        RmtInf = ET.SubElement(CdtTrfTxInf, "RmtInf")
        ET.SubElement(RmtInf, "Ustrd").text = "Payment"

    output_file = os.path.splitext(csv_file)[0] + "_SEPA.xml"
    tree = ET.ElementTree(Document)
    tree.write(output_file, encoding="utf-8", xml_declaration=True)

    return output_file, transactions


# ==== SCATTER PLOT ====
def show_scatter_plot(transactions):
    amounts = [tx["amount"] for tx in transactions]
    indexes = list(range(len(transactions)))

    total = sum(amounts)
    count = len(amounts)
    max_amt = max(amounts)
    min_amt = min(amounts)

    fig, ax = plt.subplots()
    scatter = ax.scatter(indexes, amounts)

    ax.set_title("SEPA Payments Overview")
    ax.set_xlabel("Transaction Index")
    ax.set_ylabel("Amount (EUR)")

    summary_text = (
        f"Total: €{total:.2f}\n"
        f"Transactions: {count}\n"
        f"Max: €{max_amt:.2f}\n"
        f"Min: €{min_amt:.2f}"
    )

    ax.text(0.02, 0.98, summary_text,
            transform=ax.transAxes,
            verticalalignment='top')

    cursor = mplcursors.cursor(scatter)

    @cursor.connect("add")
    def on_add(sel):
        i = sel.index
        tx = transactions[i]
        sel.annotation.set_text(f"{tx['name']}\n€{tx['amount']:.2f}")

    plt.show()


# ==== UI ====
def select_file():
    file_path = filedialog.askopenfilename(
        filetypes=[("CSV files", "*.csv")]
    )

    if not file_path:
        return

    try:
        output, transactions = generate_sepa_xml(file_path)
        messagebox.showinfo("Success", f"XML created:\n{output}")
        show_scatter_plot(transactions)

    except Exception as e:
        messagebox.showerror("Error", str(e))


# ==== MAIN WINDOW ====
root = tk.Tk()
root.title("SEPA XML Generator")
root.geometry("320x160")

label = tk.Label(root, text="Generate SEPA XML from CSV", font=("Arial", 12))
label.pack(pady=10)

btn = tk.Button(root, text="Select CSV & Generate", command=select_file)
btn.pack(expand=True)

root.mainloop()