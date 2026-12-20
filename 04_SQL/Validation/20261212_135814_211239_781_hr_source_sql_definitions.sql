-- Enterprise Business Health Intelligence
-- HR source assessment: schema snapshot only
-- Run ID: 20261212_135814_211239
-- Not intended for execution.

-- TABLE: Account
CREATE TABLE "Account" (
    "AccountID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "AccountNumber" TEXT,
    "AccountName" TEXT,
    "AccountType" TEXT,
    "AccountSubType" TEXT,
    "ParentAccountID" TEXT,
    "NormalBalance" TEXT,
    "IsActive" INTEGER
);

-- TABLE: AttendanceException
CREATE TABLE "AttendanceException" (
    "AttendanceExceptionID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "PayrollPeriodID" TEXT,
    "WorkDate" TEXT,
    "ShiftDefinitionID" TEXT,
    "EmployeeShiftRosterID" TEXT,
    "TimeClockEntryID" TEXT,
    "ExceptionType" TEXT,
    "Severity" TEXT,
    "MinutesVariance" TEXT,
    "Status" TEXT,
    "ReviewedByEmployeeID" TEXT,
    "ReviewedDate" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: BillOfMaterial
CREATE TABLE "BillOfMaterial" (
    "BOMID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ParentItemID" TEXT,
    "VersionNumber" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "Status" TEXT,
    "StandardBatchQuantity" TEXT
);

-- TABLE: BillOfMaterialLine
CREATE TABLE "BillOfMaterialLine" (
    "BOMLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "BOMID" TEXT COLLATE BINARY,
    "ComponentItemID" TEXT,
    "LineNumber" TEXT,
    "QuantityPerUnit" TEXT,
    "ScrapFactorPct" TEXT,
    FOREIGN KEY ("BOMID")
        REFERENCES "BillOfMaterial" ("BOMID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: Budget
CREATE TABLE "Budget" (
    "BudgetID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "FiscalYear" INTEGER,
    "CostCenterID" TEXT,
    "AccountID" TEXT COLLATE BINARY,
    "Month" INTEGER,
    "BudgetAmount" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("AccountID")
        REFERENCES "Account" ("AccountID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: BudgetLine
CREATE TABLE "BudgetLine" (
    "BudgetLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "FiscalYear" INTEGER,
    "Month" INTEGER,
    "AccountID" TEXT COLLATE BINARY,
    "CostCenterID" TEXT,
    "ItemID" TEXT,
    "WarehouseID" TEXT,
    "Quantity" TEXT,
    "UnitAmount" TEXT,
    "BudgetAmount" TEXT,
    "BudgetCategory" TEXT,
    "DriverType" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("AccountID")
        REFERENCES "Account" ("AccountID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: CashReceipt
CREATE TABLE "CashReceipt" (
    "CashReceiptID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ReceiptNumber" TEXT,
    "ReceiptDate" TEXT,
    "CustomerID" TEXT COLLATE BINARY,
    "SalesInvoiceID" TEXT,
    "Amount" TEXT,
    "PaymentMethod" TEXT,
    "ReferenceNumber" TEXT,
    "DepositDate" TEXT,
    "RecordedByEmployeeID" TEXT,
    FOREIGN KEY ("CustomerID")
        REFERENCES "Customer" ("CustomerID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: CashReceiptApplication
CREATE TABLE "CashReceiptApplication" (
    "CashReceiptApplicationID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CashReceiptID" TEXT COLLATE BINARY,
    "SalesInvoiceID" TEXT COLLATE BINARY,
    "ApplicationDate" TEXT,
    "AppliedAmount" TEXT,
    "AppliedByEmployeeID" TEXT,
    FOREIGN KEY ("CashReceiptID")
        REFERENCES "CashReceipt" ("CashReceiptID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("SalesInvoiceID")
        REFERENCES "SalesInvoice" ("SalesInvoiceID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: CostCenter
CREATE TABLE "CostCenter" (
    "CostCenterID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CostCenterName" TEXT,
    "ParentCostCenterID" TEXT,
    "ManagerID" TEXT,
    "IsActive" INTEGER
);

-- TABLE: CreditMemo
CREATE TABLE "CreditMemo" (
    "CreditMemoID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CreditMemoNumber" TEXT,
    "CreditMemoDate" TEXT,
    "SalesReturnID" TEXT,
    "SalesOrderID" TEXT,
    "CustomerID" TEXT,
    "OriginalSalesInvoiceID" TEXT,
    "SubTotal" TEXT,
    "FreightCreditAmount" TEXT,
    "TaxAmount" TEXT,
    "GrandTotal" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT
);

-- TABLE: CreditMemoLine
CREATE TABLE "CreditMemoLine" (
    "CreditMemoLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CreditMemoID" TEXT COLLATE BINARY,
    "SalesReturnLineID" TEXT,
    "LineNumber" TEXT,
    "ItemID" TEXT,
    "Quantity" TEXT,
    "BaseListPrice" TEXT,
    "UnitPrice" TEXT,
    "Discount" TEXT,
    "LineTotal" TEXT,
    "PriceListLineID" TEXT,
    "PromotionID" TEXT,
    "PriceOverrideApprovalID" TEXT,
    "PricingMethod" TEXT,
    FOREIGN KEY ("CreditMemoID")
        REFERENCES "CreditMemo" ("CreditMemoID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: Customer
CREATE TABLE "Customer" (
    "CustomerID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CustomerName" TEXT,
    "ContactName" TEXT,
    "Address" TEXT,
    "City" TEXT,
    "State" TEXT,
    "PostalCode" TEXT,
    "Country" TEXT,
    "Phone" TEXT,
    "Email" TEXT,
    "CreditLimit" TEXT,
    "PaymentTerms" TEXT,
    "CustomerSince" TEXT,
    "SalesRepEmployeeID" TEXT,
    "CustomerSegment" TEXT,
    "Industry" TEXT,
    "Region" TEXT,
    "IsActive" INTEGER
);

-- TABLE: CustomerRefund
CREATE TABLE "CustomerRefund" (
    "CustomerRefundID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "RefundNumber" TEXT,
    "RefundDate" TEXT,
    "CustomerID" TEXT COLLATE BINARY,
    "CreditMemoID" TEXT COLLATE BINARY,
    "Amount" TEXT,
    "PaymentMethod" TEXT,
    "ReferenceNumber" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ClearedDate" TEXT,
    FOREIGN KEY ("CustomerID")
        REFERENCES "Customer" ("CustomerID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("CreditMemoID")
        REFERENCES "CreditMemo" ("CreditMemoID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: DebtAgreement
CREATE TABLE "DebtAgreement" (
    "DebtAgreementID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "AgreementNumber" TEXT,
    "FixedAssetID" TEXT,
    "OriginationDate" TEXT,
    "PrincipalAmount" TEXT,
    "AnnualInterestRate" TEXT,
    "TermMonths" INTEGER,
    "PaymentStartDate" TEXT,
    "ScheduledPaymentAmount" TEXT,
    "NotesPayableAccountID" TEXT,
    "InterestExpenseAccountID" TEXT,
    "Status" TEXT
);

-- TABLE: DebtScheduleLine
CREATE TABLE "DebtScheduleLine" (
    "DebtScheduleLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "DebtAgreementID" TEXT COLLATE BINARY,
    "PaymentSequence" INTEGER,
    "PaymentDate" TEXT,
    "BeginningPrincipal" TEXT,
    "PrincipalAmount" TEXT,
    "InterestAmount" TEXT,
    "PaymentAmount" TEXT,
    "EndingPrincipal" TEXT,
    "JournalEntryID" TEXT COLLATE BINARY,
    "Status" TEXT,
    FOREIGN KEY ("DebtAgreementID")
        REFERENCES "DebtAgreement" ("DebtAgreementID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("JournalEntryID")
        REFERENCES "JournalEntry" ("JournalEntryID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: DemandForecast
CREATE TABLE "DemandForecast" (
    "DemandForecastID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ForecastWeekStartDate" TEXT,
    "ForecastWeekEndDate" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "WarehouseID" TEXT COLLATE BINARY,
    "BaselineForecastQuantity" TEXT,
    "ForecastQuantity" TEXT,
    "ForecastMethod" TEXT,
    "ForecastVersion" TEXT,
    "PlannerEmployeeID" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "IsCurrent" INTEGER,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("WarehouseID")
        REFERENCES "Warehouse" ("WarehouseID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: DisbursementPayment
CREATE TABLE "DisbursementPayment" (
    "DisbursementID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PaymentNumber" TEXT,
    "PaymentDate" TEXT,
    "SupplierID" TEXT COLLATE BINARY,
    "PurchaseInvoiceID" TEXT COLLATE BINARY,
    "Amount" TEXT,
    "PaymentMethod" TEXT,
    "CheckNumber" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ClearedDate" TEXT,
    FOREIGN KEY ("SupplierID")
        REFERENCES "Supplier" ("SupplierID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("PurchaseInvoiceID")
        REFERENCES "PurchaseInvoice" ("PurchaseInvoiceID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: Employee
CREATE TABLE "Employee" (
    "EmployeeID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeName" TEXT,
    "CostCenterID" TEXT COLLATE BINARY,
    "JobTitle" TEXT,
    "Email" TEXT,
    "Address" TEXT,
    "City" TEXT,
    "State" TEXT,
    "HireDate" TEXT,
    "ManagerID" TEXT,
    "EmployeeNumber" TEXT,
    "EmploymentStatus" TEXT,
    "TerminationDate" TEXT,
    "TerminationReason" TEXT,
    "JobFamily" TEXT,
    "JobLevel" TEXT,
    "WorkLocation" TEXT,
    "IsActive" INTEGER,
    "AuthorizationLevel" TEXT,
    "PayClass" TEXT,
    "BaseHourlyRate" TEXT,
    "BaseAnnualSalary" TEXT,
    "StandardHoursPerWeek" TEXT,
    "OvertimeEligible" INTEGER,
    "MaxApprovalAmount" TEXT,
    FOREIGN KEY ("CostCenterID")
        REFERENCES "CostCenter" ("CostCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: EmployeeAbsence
CREATE TABLE "EmployeeAbsence" (
    "EmployeeAbsenceID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "PayrollPeriodID" TEXT,
    "AbsenceDate" TEXT,
    "EmployeeShiftRosterID" TEXT,
    "AbsenceType" TEXT,
    "HoursAbsent" TEXT,
    "IsPaid" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: EmployeeShiftAssignment
CREATE TABLE "EmployeeShiftAssignment" (
    "EmployeeShiftAssignmentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "ShiftDefinitionID" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "WorkCenterID" TEXT,
    "IsPrimary" INTEGER,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: EmployeeShiftRoster
CREATE TABLE "EmployeeShiftRoster" (
    "EmployeeShiftRosterID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "RosterDate" TEXT,
    "ShiftDefinitionID" TEXT COLLATE BINARY,
    "WorkCenterID" TEXT,
    "ScheduledStartTime" TEXT,
    "ScheduledEndTime" TEXT,
    "ScheduledHours" TEXT,
    "RosterStatus" TEXT,
    "CreatedByEmployeeID" TEXT,
    "CreatedDate" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ShiftDefinitionID")
        REFERENCES "ShiftDefinition" ("ShiftDefinitionID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: FixedAsset
CREATE TABLE "FixedAsset" (
    "FixedAssetID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "AssetCode" TEXT,
    "AssetDescription" TEXT,
    "AssetCategory" TEXT,
    "BehaviorGroup" TEXT,
    "ItemID" TEXT,
    "AssetAccountID" TEXT,
    "AccumulatedDepreciationAccountID" TEXT,
    "DepreciationDebitAccountID" TEXT,
    "CostCenterID" TEXT,
    "WarehouseID" TEXT,
    "WorkCenterID" TEXT,
    "InServiceDate" TEXT,
    "UsefulLifeMonths" INTEGER,
    "OriginalCost" TEXT,
    "OpeningAccumulatedDepreciation" TEXT,
    "ResidualValue" TEXT,
    "Status" TEXT,
    "DisposalDate" TEXT
);

-- TABLE: FixedAssetEvent
CREATE TABLE "FixedAssetEvent" (
    "FixedAssetEventID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "FixedAssetID" TEXT COLLATE BINARY,
    "EventType" TEXT,
    "EventDate" TEXT,
    "Amount" TEXT,
    "PurchaseRequisitionID" TEXT,
    "PurchaseOrderID" TEXT,
    "GoodsReceiptID" TEXT,
    "PurchaseInvoiceID" TEXT,
    "PurchaseInvoiceLineID" TEXT,
    "DisbursementID" TEXT,
    "DebtAgreementID" TEXT,
    "JournalEntryID" TEXT COLLATE BINARY,
    "FinancingType" TEXT,
    "ProceedsAmount" TEXT,
    "Description" TEXT,
    FOREIGN KEY ("FixedAssetID")
        REFERENCES "FixedAsset" ("FixedAssetID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("JournalEntryID")
        REFERENCES "JournalEntry" ("JournalEntryID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: GLEntry
CREATE TABLE "GLEntry" (
    "GLEntryID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PostingDate" TEXT,
    "AccountID" TEXT COLLATE BINARY,
    "Debit" TEXT,
    "Credit" TEXT,
    "VoucherType" TEXT,
    "VoucherNumber" TEXT,
    "SourceDocumentType" TEXT,
    "SourceDocumentID" TEXT,
    "SourceLineID" TEXT,
    "CostCenterID" TEXT,
    "Description" TEXT,
    "CreatedByEmployeeID" TEXT,
    "CreatedDate" TEXT,
    "FiscalYear" INTEGER,
    "FiscalPeriod" INTEGER,
    FOREIGN KEY ("AccountID")
        REFERENCES "Account" ("AccountID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: GoodsReceipt
CREATE TABLE "GoodsReceipt" (
    "GoodsReceiptID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ReceiptNumber" TEXT,
    "ReceiptDate" TEXT,
    "PurchaseOrderID" TEXT COLLATE BINARY,
    "WarehouseID" TEXT,
    "ReceivedByEmployeeID" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("PurchaseOrderID")
        REFERENCES "PurchaseOrder" ("PurchaseOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: GoodsReceiptLine
CREATE TABLE "GoodsReceiptLine" (
    "GoodsReceiptLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "GoodsReceiptID" TEXT COLLATE BINARY,
    "POLineID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "QuantityReceived" TEXT,
    "ExtendedStandardCost" TEXT,
    FOREIGN KEY ("GoodsReceiptID")
        REFERENCES "GoodsReceipt" ("GoodsReceiptID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("POLineID")
        REFERENCES "PurchaseOrderLine" ("POLineID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: InventoryPolicy
CREATE TABLE "InventoryPolicy" (
    "InventoryPolicyID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ItemID" TEXT COLLATE BINARY,
    "WarehouseID" TEXT COLLATE BINARY,
    "PlanningGroup" TEXT,
    "PolicyType" TEXT,
    "SafetyStockQuantity" TEXT,
    "ReorderPointQuantity" TEXT,
    "ReorderQuantity" TEXT,
    "TargetDaysSupply" INTEGER,
    "PlanningLeadTimeDays" INTEGER,
    "PlannerEmployeeID" TEXT,
    "BuyerEmployeeID" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "IsActive" INTEGER,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("WarehouseID")
        REFERENCES "Warehouse" ("WarehouseID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: Item
CREATE TABLE "Item" (
    "ItemID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ItemCode" TEXT,
    "ItemName" TEXT,
    "ItemGroup" TEXT,
    "ItemType" TEXT,
    "StandardCost" TEXT,
    "ListPrice" TEXT,
    "UnitOfMeasure" TEXT,
    "SupplyMode" TEXT,
    "ProductionLeadTimeDays" INTEGER,
    "StandardLaborHoursPerUnit" TEXT,
    "StandardDirectLaborCost" TEXT,
    "StandardVariableOverheadCost" TEXT,
    "StandardFixedOverheadCost" TEXT,
    "StandardConversionCost" TEXT,
    "RoutingID" TEXT,
    "InventoryAccountID" TEXT,
    "RevenueAccountID" TEXT,
    "COGSAccountID" TEXT,
    "PurchaseVarianceAccountID" TEXT,
    "TaxCategory" TEXT,
    "CollectionName" TEXT,
    "StyleFamily" TEXT,
    "PrimaryMaterial" TEXT,
    "Finish" TEXT,
    "Color" TEXT,
    "SizeDescriptor" TEXT,
    "LifecycleStatus" TEXT,
    "LaunchDate" TEXT,
    "IsActive" INTEGER
);

-- TABLE: JournalEntry
CREATE TABLE "JournalEntry" (
    "JournalEntryID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EntryNumber" TEXT,
    "PostingDate" TEXT,
    "EntryType" TEXT,
    "Description" TEXT,
    "TotalAmount" TEXT,
    "CreatedByEmployeeID" TEXT,
    "CreatedDate" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "ReversesJournalEntryID" TEXT
);

-- TABLE: LaborTimeEntry
CREATE TABLE "LaborTimeEntry" (
    "LaborTimeEntryID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PayrollPeriodID" TEXT,
    "EmployeeID" TEXT COLLATE BINARY,
    "WorkOrderID" TEXT,
    "WorkOrderOperationID" TEXT,
    "TimeClockEntryID" TEXT,
    "WorkDate" TEXT,
    "LaborType" TEXT,
    "RegularHours" TEXT,
    "OvertimeHours" TEXT,
    "HourlyRateUsed" TEXT,
    "ExtendedLaborCost" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: MaterialIssue
CREATE TABLE "MaterialIssue" (
    "MaterialIssueID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "IssueNumber" TEXT,
    "WorkOrderID" TEXT COLLATE BINARY,
    "IssueDate" TEXT,
    "WarehouseID" TEXT,
    "IssuedByEmployeeID" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("WorkOrderID")
        REFERENCES "WorkOrder" ("WorkOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: MaterialIssueLine
CREATE TABLE "MaterialIssueLine" (
    "MaterialIssueLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "MaterialIssueID" TEXT COLLATE BINARY,
    "BOMLineID" TEXT,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "QuantityIssued" TEXT,
    "ExtendedStandardCost" TEXT,
    FOREIGN KEY ("MaterialIssueID")
        REFERENCES "MaterialIssue" ("MaterialIssueID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: MaterialRequirementPlan
CREATE TABLE "MaterialRequirementPlan" (
    "MaterialRequirementPlanID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "BucketWeekStartDate" TEXT,
    "BucketWeekEndDate" TEXT,
    "ParentItemID" TEXT,
    "ComponentItemID" TEXT,
    "WarehouseID" TEXT COLLATE BINARY,
    "SupplyPlanRecommendationID" TEXT,
    "GrossRequirementQuantity" TEXT,
    "ScheduledSupplyQuantity" TEXT,
    "ProjectedAvailableQuantity" TEXT,
    "NetRequirementQuantity" TEXT,
    "RecommendedOrderQuantity" TEXT,
    FOREIGN KEY ("WarehouseID")
        REFERENCES "Warehouse" ("WarehouseID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: OvertimeApproval
CREATE TABLE "OvertimeApproval" (
    "OvertimeApprovalID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "PayrollPeriodID" TEXT,
    "WorkDate" TEXT,
    "EmployeeShiftRosterID" TEXT,
    "WorkCenterID" TEXT,
    "WorkOrderID" TEXT,
    "WorkOrderOperationID" TEXT,
    "RequestedHours" TEXT,
    "ApprovedHours" TEXT,
    "ReasonCode" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: PayrollLiabilityRemittance
CREATE TABLE "PayrollLiabilityRemittance" (
    "PayrollLiabilityRemittanceID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PayrollPeriodID" TEXT COLLATE BINARY,
    "LiabilityType" TEXT,
    "RemittanceDate" TEXT,
    "Amount" TEXT,
    "AgencyOrVendor" TEXT,
    "ReferenceNumber" TEXT,
    "ClearedDate" TEXT,
    "ApprovedByEmployeeID" TEXT,
    FOREIGN KEY ("PayrollPeriodID")
        REFERENCES "PayrollPeriod" ("PayrollPeriodID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: PayrollPayment
CREATE TABLE "PayrollPayment" (
    "PayrollPaymentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PayrollRegisterID" TEXT COLLATE BINARY,
    "PaymentDate" TEXT,
    "PaymentMethod" TEXT,
    "ReferenceNumber" TEXT,
    "ClearedDate" TEXT,
    "RecordedByEmployeeID" TEXT,
    FOREIGN KEY ("PayrollRegisterID")
        REFERENCES "PayrollRegister" ("PayrollRegisterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: PayrollPeriod
CREATE TABLE "PayrollPeriod" (
    "PayrollPeriodID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PeriodNumber" TEXT,
    "PeriodStartDate" TEXT,
    "PeriodEndDate" TEXT,
    "PayDate" TEXT,
    "FiscalYear" INTEGER,
    "FiscalPeriod" INTEGER,
    "Status" TEXT
);

-- TABLE: PayrollRegister
CREATE TABLE "PayrollRegister" (
    "PayrollRegisterID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PayrollPeriodID" TEXT COLLATE BINARY,
    "EmployeeID" TEXT COLLATE BINARY,
    "CostCenterID" TEXT COLLATE BINARY,
    "GrossPay" TEXT,
    "EmployeeWithholdings" TEXT,
    "EmployerPayrollTax" TEXT,
    "EmployerBenefits" TEXT,
    "NetPay" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("PayrollPeriodID")
        REFERENCES "PayrollPeriod" ("PayrollPeriodID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("CostCenterID")
        REFERENCES "CostCenter" ("CostCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: PayrollRegisterLine
CREATE TABLE "PayrollRegisterLine" (
    "PayrollRegisterLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PayrollRegisterID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "LineType" TEXT,
    "Hours" TEXT,
    "Rate" TEXT,
    "Amount" TEXT,
    "WorkOrderID" TEXT,
    "LaborTimeEntryID" TEXT,
    FOREIGN KEY ("PayrollRegisterID")
        REFERENCES "PayrollRegister" ("PayrollRegisterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: PriceList
CREATE TABLE "PriceList" (
    "PriceListID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PriceListName" TEXT,
    "ScopeType" TEXT,
    "CustomerID" TEXT,
    "CustomerSegment" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "CurrencyCode" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT
);

-- TABLE: PriceListLine
CREATE TABLE "PriceListLine" (
    "PriceListLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PriceListID" TEXT COLLATE BINARY,
    "ItemID" TEXT COLLATE BINARY,
    "MinimumQuantity" INTEGER,
    "UnitPrice" TEXT,
    "MinimumUnitPrice" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("PriceListID")
        REFERENCES "PriceList" ("PriceListID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: PriceOverrideApproval
CREATE TABLE "PriceOverrideApproval" (
    "PriceOverrideApprovalID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SalesOrderLineID" TEXT,
    "CustomerID" TEXT,
    "ItemID" TEXT,
    "RequestedByEmployeeID" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "RequestDate" TEXT,
    "ApprovedDate" TEXT,
    "ReferenceUnitPrice" TEXT,
    "RequestedUnitPrice" TEXT,
    "ApprovedUnitPrice" TEXT,
    "ReasonCode" TEXT,
    "Status" TEXT
);

-- TABLE: ProductionCompletion
CREATE TABLE "ProductionCompletion" (
    "ProductionCompletionID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CompletionNumber" TEXT,
    "WorkOrderID" TEXT COLLATE BINARY,
    "CompletionDate" TEXT,
    "WarehouseID" TEXT,
    "ReceivedByEmployeeID" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("WorkOrderID")
        REFERENCES "WorkOrder" ("WorkOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: ProductionCompletionLine
CREATE TABLE "ProductionCompletionLine" (
    "ProductionCompletionLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ProductionCompletionID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "QuantityCompleted" TEXT,
    "ExtendedStandardMaterialCost" TEXT,
    "ExtendedStandardDirectLaborCost" TEXT,
    "ExtendedStandardVariableOverheadCost" TEXT,
    "ExtendedStandardFixedOverheadCost" TEXT,
    "ExtendedStandardConversionCost" TEXT,
    "ExtendedStandardTotalCost" TEXT,
    FOREIGN KEY ("ProductionCompletionID")
        REFERENCES "ProductionCompletion" ("ProductionCompletionID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: PromotionProgram
CREATE TABLE "PromotionProgram" (
    "PromotionID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PromotionCode" TEXT,
    "PromotionName" TEXT,
    "ScopeType" TEXT,
    "CustomerSegment" TEXT,
    "ItemGroup" TEXT,
    "CollectionName" TEXT,
    "DiscountPct" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT
);

-- TABLE: PurchaseInvoice
CREATE TABLE "PurchaseInvoice" (
    "PurchaseInvoiceID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "InvoiceNumber" TEXT,
    "InvoiceDate" TEXT,
    "ReceivedDate" TEXT,
    "DueDate" TEXT,
    "PurchaseOrderID" TEXT COLLATE BINARY,
    "SupplierID" TEXT COLLATE BINARY,
    "SubTotal" TEXT,
    "TaxAmount" TEXT,
    "GrandTotal" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("PurchaseOrderID")
        REFERENCES "PurchaseOrder" ("PurchaseOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("SupplierID")
        REFERENCES "Supplier" ("SupplierID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: PurchaseInvoiceLine
CREATE TABLE "PurchaseInvoiceLine" (
    "PILineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PurchaseInvoiceID" TEXT COLLATE BINARY,
    "POLineID" TEXT COLLATE BINARY,
    "GoodsReceiptLineID" TEXT,
    "AccrualJournalEntryID" TEXT,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "Quantity" TEXT,
    "UnitCost" TEXT,
    "LineTotal" TEXT,
    FOREIGN KEY ("PurchaseInvoiceID")
        REFERENCES "PurchaseInvoice" ("PurchaseInvoiceID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("POLineID")
        REFERENCES "PurchaseOrderLine" ("POLineID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: PurchaseOrder
CREATE TABLE "PurchaseOrder" (
    "PurchaseOrderID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PONumber" TEXT,
    "OrderDate" TEXT,
    "SupplierID" TEXT COLLATE BINARY,
    "RequisitionID" TEXT,
    "ExpectedDeliveryDate" TEXT,
    "Status" TEXT,
    "CreatedByEmployeeID" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "OrderTotal" TEXT,
    FOREIGN KEY ("SupplierID")
        REFERENCES "Supplier" ("SupplierID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: PurchaseOrderLine
CREATE TABLE "PurchaseOrderLine" (
    "POLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PurchaseOrderID" TEXT COLLATE BINARY,
    "RequisitionID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "Quantity" TEXT,
    "UnitCost" TEXT,
    "LineTotal" TEXT,
    FOREIGN KEY ("PurchaseOrderID")
        REFERENCES "PurchaseOrder" ("PurchaseOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("RequisitionID")
        REFERENCES "PurchaseRequisition" ("RequisitionID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: PurchaseRequisition
CREATE TABLE "PurchaseRequisition" (
    "RequisitionID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "RequisitionNumber" TEXT,
    "RequestDate" TEXT,
    "RequestedByEmployeeID" TEXT,
    "CostCenterID" TEXT,
    "ItemID" TEXT,
    "Quantity" TEXT,
    "EstimatedUnitCost" TEXT,
    "Justification" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "Status" TEXT,
    "SupplyPlanRecommendationID" TEXT
);

-- TABLE: RoughCutCapacityPlan
CREATE TABLE "RoughCutCapacityPlan" (
    "RoughCutCapacityPlanID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "BucketWeekStartDate" TEXT,
    "BucketWeekEndDate" TEXT,
    "WorkCenterID" TEXT COLLATE BINARY,
    "ItemID" TEXT,
    "SupplyPlanRecommendationID" TEXT,
    "PlannedLoadHours" TEXT,
    "AvailableHours" TEXT,
    "UtilizationPct" TEXT,
    "CapacityStatus" TEXT,
    FOREIGN KEY ("WorkCenterID")
        REFERENCES "WorkCenter" ("WorkCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: Routing
CREATE TABLE "Routing" (
    "RoutingID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ParentItemID" TEXT,
    "VersionNumber" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "Status" TEXT
);

-- TABLE: RoutingOperation
CREATE TABLE "RoutingOperation" (
    "RoutingOperationID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "RoutingID" TEXT COLLATE BINARY,
    "OperationSequence" INTEGER,
    "OperationCode" TEXT,
    "OperationName" TEXT,
    "WorkCenterID" TEXT COLLATE BINARY,
    "StandardSetupHours" TEXT,
    "StandardRunHoursPerUnit" TEXT,
    "StandardQueueDays" INTEGER,
    FOREIGN KEY ("RoutingID")
        REFERENCES "Routing" ("RoutingID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("WorkCenterID")
        REFERENCES "WorkCenter" ("WorkCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: SalesCommissionAccrual
CREATE TABLE "SalesCommissionAccrual" (
    "SalesCommissionAccrualID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "AccrualNumber" TEXT,
    "AccrualDate" TEXT,
    "SalesInvoiceID" TEXT COLLATE BINARY,
    "SalesInvoiceLineID" TEXT,
    "SalesOrderID" TEXT,
    "CustomerID" TEXT,
    "SalesRepEmployeeID" TEXT,
    "SalesCommissionRateID" TEXT COLLATE BINARY,
    "RevenueType" TEXT,
    "CustomerSegment" TEXT,
    "CommissionBaseAmount" TEXT,
    "CommissionRatePct" TEXT,
    "CommissionAmount" TEXT,
    "Status" TEXT,
    "CreatedByEmployeeID" TEXT,
    "CreatedDate" TEXT,
    FOREIGN KEY ("SalesInvoiceID")
        REFERENCES "SalesInvoice" ("SalesInvoiceID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("SalesCommissionRateID")
        REFERENCES "SalesCommissionRate" ("SalesCommissionRateID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: SalesCommissionAdjustment
CREATE TABLE "SalesCommissionAdjustment" (
    "SalesCommissionAdjustmentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "AdjustmentNumber" TEXT,
    "AdjustmentDate" TEXT,
    "SalesCommissionAccrualID" TEXT COLLATE BINARY,
    "CreditMemoID" TEXT,
    "CreditMemoLineID" TEXT,
    "SalesInvoiceID" TEXT,
    "SalesInvoiceLineID" TEXT,
    "SalesOrderID" TEXT,
    "CustomerID" TEXT,
    "SalesRepEmployeeID" TEXT,
    "CommissionBaseReductionAmount" TEXT,
    "CommissionRatePct" TEXT,
    "CommissionAdjustmentAmount" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("SalesCommissionAccrualID")
        REFERENCES "SalesCommissionAccrual" ("SalesCommissionAccrualID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: SalesCommissionPayment
CREATE TABLE "SalesCommissionPayment" (
    "SalesCommissionPaymentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PaymentNumber" TEXT,
    "PaymentDate" TEXT,
    "SalesRepEmployeeID" TEXT,
    "PeriodStartDate" TEXT,
    "PeriodEndDate" TEXT,
    "GrossAccrualAmount" TEXT,
    "AdjustmentAmount" TEXT,
    "NetPaymentAmount" TEXT,
    "PaymentMethod" TEXT,
    "ReferenceNumber" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ClearedDate" TEXT
);

-- TABLE: SalesCommissionPaymentLine
CREATE TABLE "SalesCommissionPaymentLine" (
    "SalesCommissionPaymentLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SalesCommissionPaymentID" TEXT COLLATE BINARY,
    "SourceDocumentType" TEXT,
    "SourceDocumentID" TEXT,
    "SourceLineID" TEXT,
    "SalesRepEmployeeID" TEXT,
    "Amount" TEXT,
    FOREIGN KEY ("SalesCommissionPaymentID")
        REFERENCES "SalesCommissionPayment" ("SalesCommissionPaymentID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: SalesCommissionRate
CREATE TABLE "SalesCommissionRate" (
    "SalesCommissionRateID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "RevenueType" TEXT,
    "CustomerSegment" TEXT,
    "RatePct" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT
);

-- TABLE: SalesInvoice
CREATE TABLE "SalesInvoice" (
    "SalesInvoiceID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "InvoiceNumber" TEXT,
    "InvoiceDate" TEXT,
    "DueDate" TEXT,
    "SalesOrderID" TEXT COLLATE BINARY,
    "CustomerID" TEXT COLLATE BINARY,
    "SubTotal" TEXT,
    "FreightAmount" TEXT,
    "TaxAmount" TEXT,
    "GrandTotal" TEXT,
    "Status" TEXT,
    "PaymentDate" TEXT,
    FOREIGN KEY ("SalesOrderID")
        REFERENCES "SalesOrder" ("SalesOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("CustomerID")
        REFERENCES "Customer" ("CustomerID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: SalesInvoiceLine
CREATE TABLE "SalesInvoiceLine" (
    "SalesInvoiceLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SalesInvoiceID" TEXT COLLATE BINARY,
    "SalesOrderLineID" TEXT COLLATE BINARY,
    "ShipmentLineID" TEXT,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "Quantity" TEXT,
    "BaseListPrice" TEXT,
    "UnitPrice" TEXT,
    "Discount" TEXT,
    "LineTotal" TEXT,
    "PriceListLineID" TEXT,
    "PromotionID" TEXT,
    "PriceOverrideApprovalID" TEXT,
    "PricingMethod" TEXT,
    FOREIGN KEY ("SalesInvoiceID")
        REFERENCES "SalesInvoice" ("SalesInvoiceID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("SalesOrderLineID")
        REFERENCES "SalesOrderLine" ("SalesOrderLineID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: SalesOrder
CREATE TABLE "SalesOrder" (
    "SalesOrderID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "OrderNumber" TEXT,
    "OrderDate" TEXT,
    "CustomerID" TEXT COLLATE BINARY,
    "RequestedDeliveryDate" TEXT,
    "Status" TEXT,
    "SalesRepEmployeeID" TEXT,
    "CostCenterID" TEXT COLLATE BINARY,
    "OrderTotal" TEXT,
    "FreightTerms" TEXT,
    "Notes" TEXT,
    FOREIGN KEY ("CustomerID")
        REFERENCES "Customer" ("CustomerID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("CostCenterID")
        REFERENCES "CostCenter" ("CostCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: SalesOrderLine
CREATE TABLE "SalesOrderLine" (
    "SalesOrderLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SalesOrderID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "Quantity" TEXT,
    "BaseListPrice" TEXT,
    "UnitPrice" TEXT,
    "Discount" TEXT,
    "LineTotal" TEXT,
    "PriceListLineID" TEXT,
    "PromotionID" TEXT,
    "PriceOverrideApprovalID" TEXT,
    "PricingMethod" TEXT,
    FOREIGN KEY ("SalesOrderID")
        REFERENCES "SalesOrder" ("SalesOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: SalesReturn
CREATE TABLE "SalesReturn" (
    "SalesReturnID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ReturnNumber" TEXT,
    "ReturnDate" TEXT,
    "CustomerID" TEXT,
    "SalesOrderID" TEXT,
    "WarehouseID" TEXT,
    "ReceivedByEmployeeID" TEXT,
    "ReasonCode" TEXT,
    "Status" TEXT
);

-- TABLE: SalesReturnLine
CREATE TABLE "SalesReturnLine" (
    "SalesReturnLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SalesReturnID" TEXT COLLATE BINARY,
    "ShipmentLineID" TEXT,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "QuantityReturned" TEXT,
    "ExtendedStandardCost" TEXT,
    FOREIGN KEY ("SalesReturnID")
        REFERENCES "SalesReturn" ("SalesReturnID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: ServiceBillingLine
CREATE TABLE "ServiceBillingLine" (
    "ServiceBillingLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ServiceEngagementID" TEXT COLLATE BINARY,
    "SalesInvoiceLineID" TEXT,
    "BillingPeriodStartDate" TEXT,
    "BillingPeriodEndDate" TEXT,
    "BilledHours" TEXT,
    "HourlyRate" TEXT,
    "LineAmount" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("ServiceEngagementID")
        REFERENCES "ServiceEngagement" ("ServiceEngagementID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: ServiceEngagement
CREATE TABLE "ServiceEngagement" (
    "ServiceEngagementID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EngagementNumber" TEXT,
    "CustomerID" TEXT COLLATE BINARY,
    "SalesOrderID" TEXT,
    "SalesOrderLineID" TEXT,
    "ItemID" TEXT,
    "LeadEmployeeID" TEXT,
    "StartDate" TEXT,
    "EndDate" TEXT,
    "PlannedHours" TEXT,
    "HourlyRate" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("CustomerID")
        REFERENCES "Customer" ("CustomerID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: ServiceEngagementAssignment
CREATE TABLE "ServiceEngagementAssignment" (
    "ServiceEngagementAssignmentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ServiceEngagementID" TEXT COLLATE BINARY,
    "EmployeeID" TEXT COLLATE BINARY,
    "AssignedRole" TEXT,
    "AssignedHours" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("ServiceEngagementID")
        REFERENCES "ServiceEngagement" ("ServiceEngagementID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: ServiceTimeEntry
CREATE TABLE "ServiceTimeEntry" (
    "ServiceTimeEntryID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ServiceEngagementID" TEXT COLLATE BINARY,
    "ServiceEngagementAssignmentID" TEXT,
    "EmployeeID" TEXT COLLATE BINARY,
    "WorkDate" TEXT,
    "BillableHours" TEXT,
    "NonBillableHours" TEXT,
    "CostRateUsed" TEXT,
    "ExtendedCost" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "BillingStatus" TEXT,
    FOREIGN KEY ("ServiceEngagementID")
        REFERENCES "ServiceEngagement" ("ServiceEngagementID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: ShiftDefinition
CREATE TABLE "ShiftDefinition" (
    "ShiftDefinitionID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ShiftCode" TEXT,
    "ShiftName" TEXT,
    "Department" TEXT,
    "WorkCenterID" TEXT,
    "StartTime" TEXT,
    "EndTime" TEXT,
    "StandardBreakMinutes" INTEGER,
    "ShiftType" TEXT,
    "IsOvernight" INTEGER,
    "IsActive" INTEGER
);

-- TABLE: Shipment
CREATE TABLE "Shipment" (
    "ShipmentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ShipmentNumber" TEXT,
    "SalesOrderID" TEXT COLLATE BINARY,
    "ShipmentDate" TEXT,
    "WarehouseID" TEXT,
    "ShippedBy" TEXT,
    "TrackingNumber" TEXT,
    "Status" TEXT,
    "DeliveryDate" TEXT,
    "FreightCost" TEXT,
    "BillableFreightAmount" TEXT,
    FOREIGN KEY ("SalesOrderID")
        REFERENCES "SalesOrder" ("SalesOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: ShipmentLine
CREATE TABLE "ShipmentLine" (
    "ShipmentLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ShipmentID" TEXT COLLATE BINARY,
    "SalesOrderLineID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "QuantityShipped" TEXT,
    "ExtendedStandardCost" TEXT,
    FOREIGN KEY ("ShipmentID")
        REFERENCES "Shipment" ("ShipmentID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("SalesOrderLineID")
        REFERENCES "SalesOrderLine" ("SalesOrderLineID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: Supplier
CREATE TABLE "Supplier" (
    "SupplierID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SupplierName" TEXT,
    "ContactName" TEXT,
    "Address" TEXT,
    "City" TEXT,
    "State" TEXT,
    "PostalCode" TEXT,
    "Country" TEXT,
    "Phone" TEXT,
    "Email" TEXT,
    "PaymentTerms" TEXT,
    "IsApproved" INTEGER,
    "TaxID" TEXT,
    "BankAccount" TEXT,
    "SupplierCategory" TEXT,
    "SupplierRiskRating" TEXT,
    "DefaultCurrency" TEXT
);

-- TABLE: SupplyPlanRecommendation
CREATE TABLE "SupplyPlanRecommendation" (
    "SupplyPlanRecommendationID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "RecommendationDate" TEXT,
    "BucketWeekStartDate" TEXT,
    "BucketWeekEndDate" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "WarehouseID" TEXT COLLATE BINARY,
    "RecommendationType" TEXT,
    "PriorityCode" TEXT,
    "SupplyMode" TEXT,
    "GrossRequirementQuantity" TEXT,
    "ProjectedAvailableQuantity" TEXT,
    "NetRequirementQuantity" TEXT,
    "RecommendedOrderQuantity" TEXT,
    "NeedByDate" TEXT,
    "ReleaseByDate" TEXT,
    "RecommendationStatus" TEXT,
    "DriverType" TEXT,
    "PlannerEmployeeID" TEXT,
    "ConvertedDocumentType" TEXT,
    "ConvertedDocumentID" TEXT,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("WarehouseID")
        REFERENCES "Warehouse" ("WarehouseID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: TimeClockEntry
CREATE TABLE "TimeClockEntry" (
    "TimeClockEntryID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "PayrollPeriodID" TEXT,
    "WorkDate" TEXT,
    "ShiftDefinitionID" TEXT COLLATE BINARY,
    "EmployeeShiftRosterID" TEXT,
    "OvertimeApprovalID" TEXT,
    "WorkCenterID" TEXT,
    "WorkOrderID" TEXT,
    "WorkOrderOperationID" TEXT,
    "ClockInTime" TEXT,
    "ClockOutTime" TEXT,
    "BreakMinutes" INTEGER,
    "RegularHours" TEXT,
    "OvertimeHours" TEXT,
    "ClockStatus" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ShiftDefinitionID")
        REFERENCES "ShiftDefinition" ("ShiftDefinitionID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: TimeClockPunch
CREATE TABLE "TimeClockPunch" (
    "TimeClockPunchID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "PayrollPeriodID" TEXT,
    "WorkDate" TEXT,
    "EmployeeShiftRosterID" TEXT,
    "TimeClockEntryID" TEXT,
    "WorkCenterID" TEXT,
    "PunchTimestamp" TEXT,
    "PunchType" TEXT,
    "PunchSource" TEXT,
    "SequenceNumber" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: Warehouse
CREATE TABLE "Warehouse" (
    "WarehouseID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WarehouseName" TEXT,
    "Address" TEXT,
    "City" TEXT,
    "State" TEXT,
    "ManagerID" TEXT
);

-- TABLE: WorkCenter
CREATE TABLE "WorkCenter" (
    "WorkCenterID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkCenterCode" TEXT,
    "WorkCenterName" TEXT,
    "Department" TEXT,
    "WarehouseID" TEXT,
    "ManagerEmployeeID" TEXT,
    "NominalDailyCapacityHours" TEXT,
    "IsActive" INTEGER
);

-- TABLE: WorkCenterCalendar
CREATE TABLE "WorkCenterCalendar" (
    "WorkCenterCalendarID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkCenterID" TEXT COLLATE BINARY,
    "CalendarDate" TEXT,
    "IsWorkingDay" INTEGER,
    "AvailableHours" TEXT,
    "ExceptionReason" TEXT,
    FOREIGN KEY ("WorkCenterID")
        REFERENCES "WorkCenter" ("WorkCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: WorkOrder
CREATE TABLE "WorkOrder" (
    "WorkOrderID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkOrderNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "BOMID" TEXT COLLATE BINARY,
    "RoutingID" TEXT COLLATE BINARY,
    "WarehouseID" TEXT,
    "PlannedQuantity" TEXT,
    "ReleasedDate" TEXT,
    "DueDate" TEXT,
    "CompletedDate" TEXT,
    "ClosedDate" TEXT,
    "Status" TEXT,
    "CostCenterID" TEXT COLLATE BINARY,
    "ReleasedByEmployeeID" TEXT,
    "ClosedByEmployeeID" TEXT,
    "SupplyPlanRecommendationID" TEXT,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("BOMID")
        REFERENCES "BillOfMaterial" ("BOMID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("RoutingID")
        REFERENCES "Routing" ("RoutingID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("CostCenterID")
        REFERENCES "CostCenter" ("CostCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: WorkOrderClose
CREATE TABLE "WorkOrderClose" (
    "WorkOrderCloseID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkOrderID" TEXT COLLATE BINARY,
    "CloseDate" TEXT,
    "MaterialVarianceAmount" TEXT,
    "DirectLaborVarianceAmount" TEXT,
    "OverheadVarianceAmount" TEXT,
    "ConversionVarianceAmount" TEXT,
    "TotalVarianceAmount" TEXT,
    "Status" TEXT,
    "ClosedByEmployeeID" TEXT,
    FOREIGN KEY ("WorkOrderID")
        REFERENCES "WorkOrder" ("WorkOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: WorkOrderOperation
CREATE TABLE "WorkOrderOperation" (
    "WorkOrderOperationID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkOrderID" TEXT COLLATE BINARY,
    "RoutingOperationID" TEXT,
    "OperationSequence" INTEGER,
    "WorkCenterID" TEXT COLLATE BINARY,
    "PlannedQuantity" TEXT,
    "PlannedLoadHours" TEXT,
    "PlannedStartDate" TEXT,
    "PlannedEndDate" TEXT,
    "ActualStartDate" TEXT,
    "ActualEndDate" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("WorkOrderID")
        REFERENCES "WorkOrder" ("WorkOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("WorkCenterID")
        REFERENCES "WorkCenter" ("WorkCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: WorkOrderOperationSchedule
CREATE TABLE "WorkOrderOperationSchedule" (
    "WorkOrderOperationScheduleID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkOrderOperationID" TEXT COLLATE BINARY,
    "WorkCenterID" TEXT,
    "ScheduleDate" TEXT,
    "ScheduledHours" TEXT,
    FOREIGN KEY ("WorkOrderOperationID")
        REFERENCES "WorkOrderOperation" ("WorkOrderOperationID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

-- TABLE: audit_data_loading
CREATE TABLE audit_data_loading (

    load_id INTEGER PRIMARY KEY,

    table_name TEXT NOT NULL,

    source_file TEXT NOT NULL,

    expected_records INTEGER,

    loaded_records INTEGER,

    load_started_at TEXT,

    load_completed_at TEXT,

    load_status TEXT NOT NULL,

    error_message TEXT

);

-- TABLE: audit_database_validation
CREATE TABLE audit_database_validation (

    validation_id INTEGER PRIMARY KEY,

    validation_stage TEXT NOT NULL,

    validation_test TEXT NOT NULL,

    expected_result TEXT,

    actual_result TEXT,

    validation_status TEXT NOT NULL,

    validated_at TEXT DEFAULT CURRENT_TIMESTAMP

);

-- TABLE: audit_project_metadata
CREATE TABLE audit_project_metadata (

    metadata_id INTEGER PRIMARY KEY,

    project_name TEXT NOT NULL,

    dataset_name TEXT NOT NULL,

    database_engine TEXT NOT NULL,

    expected_tables INTEGER NOT NULL,

    expected_records INTEGER NOT NULL,

    expected_columns INTEGER NOT NULL,

    database_created_at TEXT NOT NULL,

    project_status TEXT NOT NULL

);

-- VIEW: vw_fin_account_activity
CREATE VIEW "vw_fin_account_activity" AS
SELECT
            FiscalYear,
            FiscalPeriod,
            AccountID,
            AccountNumber,
            AccountName,
            AccountType,
            AccountSubType,
            FinancialCategory,
            COUNT(*) AS LedgerRecordCount,
            SUM(DebitMinor) AS TotalDebitMinor,
            SUM(CreditMinor) AS TotalCreditMinor,
            SUM(DebitMinor - CreditMinor)
                AS NetDebitMovementMinor,
            SUM(
                CASE WHEN TransactionClassification = 'Opening'
                THEN DebitMinor - CreditMinor
                ELSE 0 END
            ) AS OpeningMovementMinor,
            SUM(
                CASE WHEN TransactionClassification = 'Closing'
                THEN DebitMinor - CreditMinor
                ELSE 0 END
            ) AS ClosingMovementMinor,
            SUM(
                CASE WHEN TransactionClassification = 'Ordinary'
                THEN DebitMinor - CreditMinor
                ELSE 0 END
            ) AS OrdinaryMovementMinor
        FROM vw_fin_general_ledger
        GROUP BY
            FiscalYear,
            FiscalPeriod,
            AccountID,
            AccountNumber,
            AccountName,
            AccountType,
            AccountSubType,
            FinancialCategory;

-- VIEW: vw_fin_account_mapping
CREATE VIEW "vw_fin_account_mapping" AS
WITH mapping(
            AccountID,
            AccountNumber,
            AccountName,
            AccountType,
            AccountSubType,
            NormalBalance,
            FinancialCategory,
            FinancialStatement,
            ManagementExpenseCategory
        ) AS (
            VALUES
            ('4', '1030', 'Allowance for Doubtful Accounts', 'Asset', 'Contra Current Asset', 'Credit', 'Contra Current Assets', 'Balance Sheet', 'Not applicable'),
('16', '1150', 'Accumulated Depreciation - Furniture and Fixtures', 'Asset', 'Contra Fixed Asset', 'Credit', 'Accumulated Depreciation', 'Balance Sheet', 'Not applicable'),
('17', '1160', 'Accumulated Depreciation - Warehouse Equipment', 'Asset', 'Contra Fixed Asset', 'Credit', 'Accumulated Depreciation', 'Balance Sheet', 'Not applicable'),
('18', '1170', 'Accumulated Depreciation - Office Equipment', 'Asset', 'Contra Fixed Asset', 'Credit', 'Accumulated Depreciation', 'Balance Sheet', 'Not applicable'),
('100', '1186', 'Accumulated Depreciation - Manufacturing Equipment', 'Asset', 'Contra Fixed Asset', 'Credit', 'Accumulated Depreciation', 'Balance Sheet', 'Not applicable'),
('2', '1010', 'Cash and Cash Equivalents', 'Asset', 'Current Asset', 'Debit', 'Current Assets', 'Balance Sheet', 'Not applicable'),
('3', '1020', 'Accounts Receivable', 'Asset', 'Current Asset', 'Debit', 'Current Assets', 'Balance Sheet', 'Not applicable'),
('5', '1040', 'Inventory - Finished Goods', 'Asset', 'Current Asset', 'Debit', 'Current Assets', 'Balance Sheet', 'Not applicable'),
('6', '1045', 'Inventory - Materials and Packaging', 'Asset', 'Current Asset', 'Debit', 'Current Assets', 'Balance Sheet', 'Not applicable'),
('91', '1046', 'Inventory - Work in Process', 'Asset', 'Current Asset', 'Debit', 'Current Assets', 'Balance Sheet', 'Not applicable'),
('7', '1050', 'Prepaid Expenses', 'Asset', 'Current Asset', 'Debit', 'Current Assets', 'Balance Sheet', 'Not applicable'),
('8', '1060', 'Employee Advances', 'Asset', 'Current Asset', 'Debit', 'Current Assets', 'Balance Sheet', 'Not applicable'),
('9', '1070', 'Vendor Advances', 'Asset', 'Current Asset', 'Debit', 'Current Assets', 'Balance Sheet', 'Not applicable'),
('10', '1080', 'Other Current Assets', 'Asset', 'Current Asset', 'Debit', 'Current Assets', 'Balance Sheet', 'Not applicable'),
('92', '1090', 'Manufacturing Cost Clearing', 'Asset', 'Current Asset', 'Debit', 'Current Assets', 'Balance Sheet', 'Not applicable'),
('87', '8020', 'Suspense and Clearing', 'Asset', 'Current Asset', 'Debit', 'Current Assets', 'Balance Sheet', 'Not applicable'),
('12', '1110', 'Furniture and Fixtures', 'Asset', 'Fixed Asset', 'Debit', 'Gross Fixed Assets', 'Balance Sheet', 'Not applicable'),
('13', '1120', 'Warehouse Equipment', 'Asset', 'Fixed Asset', 'Debit', 'Gross Fixed Assets', 'Balance Sheet', 'Not applicable'),
('14', '1130', 'Office Equipment', 'Asset', 'Fixed Asset', 'Debit', 'Gross Fixed Assets', 'Balance Sheet', 'Not applicable'),
('15', '1140', 'Leasehold Improvements', 'Asset', 'Fixed Asset', 'Debit', 'Gross Fixed Assets', 'Balance Sheet', 'Not applicable'),
('99', '1185', 'Manufacturing Equipment', 'Asset', 'Fixed Asset', 'Debit', 'Gross Fixed Assets', 'Balance Sheet', 'Not applicable'),
('1', '1000', 'Assets', 'Asset', 'Header', 'Debit', 'Header Account', 'Header', 'Not applicable'),
('11', '1100', 'Fixed Assets', 'Asset', 'Header', 'Debit', 'Header Account', 'Header', 'Not applicable'),
('19', '1180', 'Intangible Assets', 'Asset', 'Noncurrent Asset', 'Debit', 'Other Noncurrent Assets', 'Balance Sheet', 'Not applicable'),
('20', '1190', 'Other Noncurrent Assets', 'Asset', 'Noncurrent Asset', 'Debit', 'Other Noncurrent Assets', 'Balance Sheet', 'Not applicable'),
('86', '8010', 'Income Summary', 'Equity', 'Closing', 'Credit', 'Closing Account', 'Closing Control', 'Not applicable'),
('39', '3040', 'Dividends or Owner Distributions', 'Equity', 'Contra Equity', 'Debit', 'Contra Equity', 'Balance Sheet', 'Not applicable'),
('36', '3010', 'Common Stock', 'Equity', 'Equity', 'Credit', 'Equity', 'Balance Sheet', 'Not applicable'),
('37', '3020', 'Additional Paid-In Capital', 'Equity', 'Equity', 'Credit', 'Equity', 'Balance Sheet', 'Not applicable'),
('38', '3030', 'Retained Earnings', 'Equity', 'Equity', 'Credit', 'Equity', 'Balance Sheet', 'Not applicable'),
('40', '3050', 'Current Year Earnings', 'Equity', 'Equity', 'Credit', 'Equity', 'Balance Sheet', 'Not applicable'),
('35', '3000', 'Equity', 'Equity', 'Header', 'Credit', 'Header Account', 'Header', 'Not applicable'),
('85', '8000', 'Closing and Summary', 'Equity', 'Header', 'Credit', 'Header Account', 'Header', 'Not applicable'),
('50', '5010', 'COGS - Furniture', 'Expense', 'COGS', 'Debit', 'Cost of Goods Sold', 'Income Statement', 'Not applicable'),
('51', '5020', 'COGS - Lighting', 'Expense', 'COGS', 'Debit', 'Cost of Goods Sold', 'Income Statement', 'Not applicable'),
('52', '5030', 'COGS - Textiles', 'Expense', 'COGS', 'Debit', 'Cost of Goods Sold', 'Income Statement', 'Not applicable'),
('53', '5040', 'COGS - Accessories', 'Expense', 'COGS', 'Debit', 'Cost of Goods Sold', 'Income Statement', 'Not applicable'),
('54', '5050', 'Freight-Out Expense', 'Expense', 'COGS', 'Debit', 'Cost of Goods Sold', 'Income Statement', 'Not applicable'),
('55', '5060', 'Purchase Price Variance', 'Expense', 'COGS', 'Debit', 'Cost of Goods Sold', 'Income Statement', 'Not applicable'),
('56', '5070', 'Inventory Adjustments', 'Expense', 'COGS', 'Debit', 'Cost of Goods Sold', 'Income Statement', 'Not applicable'),
('93', '5080', 'Manufacturing Variance', 'Expense', 'COGS', 'Debit', 'Cost of Goods Sold', 'Income Statement', 'Not applicable'),
('49', '5000', 'Cost of Goods Sold', 'Expense', 'Header', 'Debit', 'Header Account', 'Header', 'Not applicable'),
('57', '6000', 'Operating Expenses', 'Expense', 'Header', 'Debit', 'Header Account', 'Header', 'Not applicable'),
('58', '6010', 'Salaries Expense - Sales', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Salaries and Wages'),
('59', '6020', 'Salaries Expense - Warehouse', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Salaries and Wages'),
('60', '6030', 'Salaries Expense - Administration', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Salaries and Wages'),
('61', '6040', 'Salaries Expense - Customer Service', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Salaries and Wages'),
('62', '6050', 'Salaries Expense - Executive', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Salaries and Wages'),
('63', '6060', 'Payroll Taxes and Benefits', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Payroll Taxes and Benefits'),
('64', '6070', 'Rent Expense - Warehouse', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Rent and Facilities'),
('65', '6080', 'Rent Expense - Office', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Rent and Facilities'),
('66', '6090', 'Utilities Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Utilities and Insurance'),
('67', '6100', 'Insurance Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Utilities and Insurance'),
('68', '6110', 'Office Supplies Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Office and Warehouse Supplies'),
('69', '6120', 'Repairs and Maintenance Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Repairs and Maintenance'),
('70', '6130', 'Depreciation Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Depreciation'),
('71', '6140', 'IT and Software Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'IT and Software'),
('72', '6150', 'Marketing and Promotion Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Marketing and Promotion'),
('73', '6160', 'Travel and Entertainment Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Travel and Entertainment'),
('74', '6170', 'Bad Debt Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Bad Debt'),
('75', '6180', 'Professional Fees Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Professional Fees'),
('76', '6190', 'Bank Fees Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Banking Fees'),
('77', '6200', 'Miscellaneous Administrative Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Administrative Expenses'),
('78', '6210', 'Warehouse Supplies Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Office and Warehouse Supplies'),
('79', '6220', 'Research and Development Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Research and Development'),
('88', '6230', 'Salaries Expense - Purchasing', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Salaries and Wages'),
('89', '6240', 'Salaries Expense - Marketing', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Salaries and Wages'),
('90', '6250', 'Salaries Expense - Research and Development', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Salaries and Wages'),
('94', '6260', 'Salaries Expense - Manufacturing', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Salaries and Wages'),
('95', '6270', 'Factory Overhead Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Factory Overhead'),
('102', '6280', 'Salaries Expense - Design Services', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Salaries and Wages'),
('104', '6290', 'Sales Commission Expense', 'Expense', 'Operating Expense', 'Debit', 'Operating Expenses', 'Income Statement', 'Sales Commissions'),
('83', '7030', 'Interest Expense', 'Expense', 'Other Expense', 'Debit', 'Other Expenses', 'Income Statement', 'Not applicable'),
('22', '2010', 'Accounts Payable', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('23', '2020', 'Goods Received Not Invoiced', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('24', '2030', 'Accrued Payroll', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('96', '2031', 'Payroll Tax Withholdings Payable', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('97', '2032', 'Employer Payroll Taxes Payable', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('98', '2033', 'Employee Benefits and Other Deductions Payable', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('103', '2034', 'Sales Commission Payable', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('25', '2040', 'Accrued Expenses', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('26', '2050', 'Sales Tax Payable', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('27', '2060', 'Customer Deposits and Unapplied Cash', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('28', '2070', 'Deferred Revenue', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('29', '2080', 'Interest Payable', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('30', '2090', 'Other Current Liabilities', 'Liability', 'Current Liability', 'Credit', 'Current Liabilities', 'Balance Sheet', 'Not applicable'),
('21', '2000', 'Liabilities', 'Liability', 'Header', 'Credit', 'Header Account', 'Header', 'Not applicable'),
('31', '2100', 'Long-Term Liabilities', 'Liability', 'Header', 'Credit', 'Header Account', 'Header', 'Not applicable'),
('32', '2110', 'Notes Payable', 'Liability', 'Long-Term Liability', 'Credit', 'Long-Term Liabilities', 'Balance Sheet', 'Not applicable'),
('33', '2120', 'Lease Liability', 'Liability', 'Long-Term Liability', 'Credit', 'Long-Term Liabilities', 'Balance Sheet', 'Not applicable'),
('34', '2130', 'Other Long-Term Liabilities', 'Liability', 'Long-Term Liability', 'Credit', 'Long-Term Liabilities', 'Balance Sheet', 'Not applicable'),
('47', '4060', 'Sales Returns and Allowances', 'Revenue', 'Contra Revenue', 'Debit', 'Contra Revenue', 'Income Statement', 'Not applicable'),
('48', '4070', 'Sales Discounts', 'Revenue', 'Contra Revenue', 'Debit', 'Contra Revenue', 'Income Statement', 'Not applicable'),
('41', '4000', 'Revenue', 'Revenue', 'Header', 'Credit', 'Header Account', 'Header', 'Not applicable'),
('80', '7000', 'Other Income and Expense', 'Revenue', 'Header', 'Credit', 'Header Account', 'Header', 'Not applicable'),
('42', '4010', 'Sales Revenue - Furniture', 'Revenue', 'Operating Revenue', 'Credit', 'Gross Operating Revenue', 'Income Statement', 'Not applicable'),
('43', '4020', 'Sales Revenue - Lighting', 'Revenue', 'Operating Revenue', 'Credit', 'Gross Operating Revenue', 'Income Statement', 'Not applicable'),
('44', '4030', 'Sales Revenue - Textiles', 'Revenue', 'Operating Revenue', 'Credit', 'Gross Operating Revenue', 'Income Statement', 'Not applicable'),
('45', '4040', 'Sales Revenue - Accessories', 'Revenue', 'Operating Revenue', 'Credit', 'Gross Operating Revenue', 'Income Statement', 'Not applicable'),
('46', '4050', 'Freight Revenue', 'Revenue', 'Operating Revenue', 'Credit', 'Gross Operating Revenue', 'Income Statement', 'Not applicable'),
('101', '4080', 'Sales Revenue - Design Services', 'Revenue', 'Operating Revenue', 'Credit', 'Gross Operating Revenue', 'Income Statement', 'Not applicable'),
('81', '7010', 'Interest Income', 'Revenue', 'Other Income', 'Credit', 'Other Income', 'Income Statement', 'Not applicable'),
('82', '7020', 'Gain or Loss on Asset Disposal', 'Revenue', 'Other Income or Expense', 'Credit', 'Other Gains or Losses', 'Income Statement', 'Not applicable'),
('84', '7040', 'Foreign Exchange Gain or Loss', 'Revenue', 'Other Income or Expense', 'Credit', 'Other Gains or Losses', 'Income Statement', 'Not applicable')
        )
        SELECT
            a.AccountID,
            a.AccountNumber,
            a.AccountName,
            a.AccountType,
            a.AccountSubType,
            a.NormalBalance,
            a.ParentAccountID,
            a.IsActive,
            m.FinancialCategory,
            m.FinancialStatement,
            m.ManagementExpenseCategory,
            CASE
                WHEN m.AccountID IS NOT NULL
                 AND COALESCE(a.AccountNumber, '')
                     = m.AccountNumber
                 AND COALESCE(a.AccountName, '')
                     = m.AccountName
                 AND COALESCE(a.AccountType, '')
                     = m.AccountType
                 AND COALESCE(a.AccountSubType, '')
                     = m.AccountSubType
                 AND COALESCE(a.NormalBalance, '')
                     = m.NormalBalance
                THEN 1
                ELSE 0
            END AS MappingConsistent
        FROM Account a
        LEFT JOIN mapping m
            ON a.AccountID = m.AccountID;

-- VIEW: vw_fin_annual_income_statement
CREATE VIEW "vw_fin_annual_income_statement" AS
WITH annual AS (
            SELECT
                FiscalYear,
                COUNT(DISTINCT FiscalPeriod)
                    AS ObservedReportingPeriods,
                MIN(FirstPostingDate)
                    AS FirstPostingDate,
                MAX(LastPostingDate)
                    AS LastPostingDate,
                SUM(GrossRevenueMinor)
                    AS GrossRevenueMinor,
                SUM(RevenueDeductionsMinor)
                    AS RevenueDeductionsMinor,
                SUM(NetRevenueMinor)
                    AS NetRevenueMinor,
                SUM(COGSMinor)
                    AS COGSMinor,
                SUM(GrossProfitMinor)
                    AS GrossProfitMinor,
                SUM(OperatingExpensesMinor)
                    AS OperatingExpensesMinor,
                SUM(OperatingProfitMinor)
                    AS OperatingProfitMinor,
                SUM(OtherIncomeMinor)
                    AS OtherIncomeMinor,
                SUM(OtherGainsLossesMinor)
                    AS OtherGainsLossesMinor,
                SUM(OtherExpensesMinor)
                    AS OtherExpensesMinor,
                SUM(ProfitBeforeTaxMinor)
                    AS ProfitBeforeTaxMinor
            FROM vw_fin_monthly_income_statement
            GROUP BY FiscalYear
        )
        SELECT *,
            CASE WHEN NetRevenueMinor > 0
                THEN 100.0 * GrossProfitMinor / NetRevenueMinor
                ELSE NULL
            END AS GrossProfitMarginPct,
            CASE WHEN NetRevenueMinor > 0
                THEN 100.0 * OperatingProfitMinor / NetRevenueMinor
                ELSE NULL
            END AS OperatingProfitMarginPct,
            CASE
                WHEN ObservedReportingPeriods = 12
                    THEN '12 periods observed'
                ELSE 'Partial year coverage'
            END AS PeriodCoverage,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM annual;

-- VIEW: vw_fin_cost_centre_expenses
CREATE VIEW "vw_fin_cost_centre_expenses" AS
WITH expenses AS (
            SELECT
                FiscalYear,
                FiscalPeriod,
                CostCenterID,
                CostCenterName,
                COUNT(*) AS LedgerRecordCount,
                SUM(CASE
                    WHEN FinancialCategory = 'Operating Expenses'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS OperatingExpensesMinor,
                SUM(CASE
                    WHEN FinancialCategory = 'Cost of Goods Sold'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS COGSMinor
            FROM vw_fin_general_ledger
            WHERE TransactionClassification = 'Ordinary'
            AND FinancialCategory IN (
                'Operating Expenses',
                'Cost of Goods Sold'
            )
            GROUP BY
                FiscalYear,
                FiscalPeriod,
                CostCenterID,
                CostCenterName
        )
        SELECT *,
            OperatingExpensesMinor + COGSMinor
                AS CombinedOperatingCostsMinor
        FROM expenses;

-- VIEW: vw_fin_general_ledger
CREATE VIEW "vw_fin_general_ledger" AS
SELECT
            g.GLEntryID,
            g.PostingDate,
            g.FiscalYear,
            g.FiscalPeriod,
            g.AccountID,
            a.AccountNumber,
            a.AccountName,
            a.AccountType,
            a.AccountSubType,
            a.NormalBalance,
            a.FinancialCategory,
            a.FinancialStatement,
            a.ManagementExpenseCategory,
            g.CostCenterID,
            CASE
                WHEN g.CostCenterID IS NULL
                    THEN 'Unallocated'
                WHEN c.CostCenterID IS NULL
                    THEN 'Unmatched cost centre'
                ELSE COALESCE(
                    c."CostCenterName",
                    g.CostCenterID
                )
            END AS CostCenterName,
            g.VoucherType,
            g.VoucherNumber,
            g.SourceDocumentType,
            g.SourceDocumentID,
            g.SourceLineID,
            j.JournalEntryID,
            j.EntryType,
            CASE
                WHEN (
                    g.SourceDocumentType = 'JournalEntry'
                    OR g.VoucherType = 'JournalEntry'
                )
                AND j.JournalEntryID IS NULL
                    THEN 'Unmatched Journal'
                ELSE COALESCE(
                    j.JournalClassification,
                    'Ordinary'
                )
            END AS TransactionClassification,
            g.Debit AS OriginalDebit,
            g.Credit AS OriginalCredit,
            CAST(ROUND(CAST(g.Debit AS REAL) * 100, 0) AS INTEGER) AS DebitMinor,
            CAST(ROUND(CAST(g.Credit AS REAL) * 100, 0) AS INTEGER) AS CreditMinor,
            g.Description
        FROM GLEntry g
        LEFT JOIN vw_fin_account_mapping a
            ON g.AccountID = a.AccountID
        LEFT JOIN vw_fin_journal_classification j
            ON g.SourceDocumentID = j.JournalEntryID
            AND (
                g.SourceDocumentType = 'JournalEntry'
                OR g.VoucherType = 'JournalEntry'
            )
        LEFT JOIN CostCenter c
            ON g.CostCenterID = c.CostCenterID;

-- VIEW: vw_fin_journal_classification
CREATE VIEW "vw_fin_journal_classification" AS
SELECT
            JournalEntryID,
            EntryNumber,
            PostingDate,
            EntryType,
            Description,
            TotalAmount,
            CASE
                WHEN EntryType = 'Opening'
                    THEN 'Opening'
                WHEN EntryType IN (
                    'Year-End Close - P&L to Income Summary',
                    'Year-End Close - Income Summary to Retained Earnings'
                )
                    THEN 'Closing'
                ELSE 'Ordinary'
            END AS JournalClassification
        FROM JournalEntry;

-- VIEW: vw_fin_monthly_income_statement
CREATE VIEW "vw_fin_monthly_income_statement" AS
WITH monthly AS (
            SELECT
                FiscalYear,
                FiscalPeriod,
                MIN(PostingDate) AS FirstPostingDate,
                MAX(PostingDate) AS LastPostingDate,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Gross Operating Revenue'
                    THEN CreditMinor - DebitMinor
                    ELSE 0 END) AS GrossRevenueMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Contra Revenue'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS RevenueDeductionsMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Cost of Goods Sold'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS COGSMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Operating Expenses'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS OperatingExpensesMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Other Income'
                    THEN CreditMinor - DebitMinor
                    ELSE 0 END) AS OtherIncomeMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Other Gains or Losses'
                    THEN CreditMinor - DebitMinor
                    ELSE 0 END) AS OtherGainsLossesMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Other Expenses'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS OtherExpensesMinor

            FROM vw_fin_general_ledger
            GROUP BY FiscalYear, FiscalPeriod
        ),
        revenue AS (
            SELECT *,
                GrossRevenueMinor - RevenueDeductionsMinor
                    AS NetRevenueMinor
            FROM monthly
        ),
        profit AS (
            SELECT *,
                NetRevenueMinor - COGSMinor
                    AS GrossProfitMinor,
                NetRevenueMinor - COGSMinor
                    - OperatingExpensesMinor
                    AS OperatingProfitMinor
            FROM revenue
        )
        SELECT *,
            CASE WHEN NetRevenueMinor > 0
                THEN 100.0 * GrossProfitMinor / NetRevenueMinor
                ELSE NULL
            END AS GrossProfitMarginPct,
            CASE WHEN NetRevenueMinor > 0
                THEN 100.0 * OperatingProfitMinor / NetRevenueMinor
                ELSE NULL
            END AS OperatingProfitMarginPct,
            OperatingProfitMinor
                + OtherIncomeMinor
                + OtherGainsLossesMinor
                - OtherExpensesMinor
                AS ProfitBeforeTaxMinor,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM profit;

-- VIEW: vw_fin_monthly_trial_balance
CREATE VIEW "vw_fin_monthly_trial_balance" AS
SELECT
            FiscalYear,
            FiscalPeriod,
            COUNT(*) AS LedgerRecordCount,
            SUM(DebitMinor) AS TotalDebitMinor,
            SUM(CreditMinor) AS TotalCreditMinor,
            SUM(DebitMinor - CreditMinor)
                AS BalanceDifferenceMinor,
            CASE
                WHEN SUM(DebitMinor - CreditMinor) = 0
                    THEN 1
                ELSE 0
            END AS PeriodBalanced,
            'Monthly ledger movement' AS BalanceScope
        FROM vw_fin_general_ledger
        GROUP BY FiscalYear, FiscalPeriod;

-- VIEW: vw_inv_demand_forecast
CREATE VIEW "vw_inv_demand_forecast" AS
SELECT
            f.DemandForecastID,
            f.ItemID,
            f.WarehouseID,
            i.UnitOfMeasure,
            i.ItemType,
            i.PhysicalInventoryCandidateFlag,
            f.ForecastWeekStartDate,
            f.ForecastWeekEndDate,

            CAST(f.BaselineForecastQuantity AS REAL)
                AS BaselineForecastQuantity,

            CAST(f.ForecastQuantity AS REAL)
                AS ForecastQuantity,

            CAST(f.ForecastQuantity AS REAL)
            - CAST(f.BaselineForecastQuantity AS REAL)
                AS ForecastAdjustmentQuantity,

            f.ForecastMethod,
            f.ForecastVersion,
            f.PlannerEmployeeID,
            f.ApprovedByEmployeeID,
            f.ApprovedDate,
            f.IsCurrent,

            CASE
                WHEN f.ApprovedDate IS NOT NULL
                 AND TRIM(f.ApprovedDate) <> ''
                THEN 1 ELSE 0
            END AS ApprovalDateRecordedFlag

        FROM DemandForecast AS f

        LEFT JOIN vw_inv_item AS i
            ON f.ItemID = i.ItemID;

-- VIEW: vw_inv_forecast_weekly
CREATE VIEW "vw_inv_forecast_weekly" AS
SELECT
            ItemID,
            WarehouseID,
            ForecastWeekStartDate,
            UnitOfMeasure,

            COUNT(*) AS CurrentForecastRecords,

            SUM(BaselineForecastQuantity)
                AS BaselineForecastQuantity,

            SUM(ForecastQuantity)
                AS ForecastQuantity,

            SUM(ForecastAdjustmentQuantity)
                AS ForecastAdjustmentQuantity,

            SUM(ApprovalDateRecordedFlag)
                AS RecordsWithApprovalDate

        FROM vw_inv_demand_forecast

        WHERE IsCurrent = 1

        GROUP BY
            ItemID,
            WarehouseID,
            ForecastWeekStartDate,
            UnitOfMeasure;

-- VIEW: vw_inv_goods_receipt
CREATE VIEW "vw_inv_goods_receipt" AS
SELECT
            GoodsReceiptID,
            ReceiptNumber,
            ReceiptDate,
            PurchaseOrderID,
            WarehouseID,
            ReceivedByEmployeeID,
            Status,

            CASE
                WHEN Status IN (
                    'Received',
                    'Partially Received'
                )
                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag

        FROM GoodsReceipt;

-- VIEW: vw_inv_goods_receipt_line
CREATE VIEW "vw_inv_goods_receipt_line" AS
SELECT
            l.GoodsReceiptLineID AS SourceLineID,
            h.GoodsReceiptID AS SourceHeaderID,

            'PURCHASE_RECEIPT' AS MovementType,
            'INBOUND' AS MovementDirection,

            h.ReceiptDate AS MovementDate,

            SUBSTR(h.ReceiptDate, 1, 7)
                AS MovementMonth,

            h.WarehouseID,
            l.ItemID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            h.Status AS SourceStatus,

            CAST(l.QuantityReceived AS REAL)
                AS RecordedQuantity,

            CAST(
                ROUND(
                    CAST(l.ExtendedStandardCost AS REAL) * 100
                )
                AS INTEGER
            ) AS RecordedStandardCostMinor,

            CASE
                WHEN h.Status IN ('Received', 'Partially Received')
                 AND i.PhysicalInventoryCandidateFlag = 1
                 AND h.GoodsReceiptID IS NOT NULL
                 AND w.WarehouseID IS NOT NULL
                 AND i.ItemID IS NOT NULL
                 AND i.UnitOfMeasure IS NOT NULL
                 AND l.QuantityReceived IS NOT NULL
                 AND julianday(h.ReceiptDate) IS NOT NULL

                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag,

            CASE
                WHEN 'PURCHASE_RECEIPT' = 'CUSTOMER_RETURN'
                THEN 1 ELSE 0
            END AS ReturnDispositionUnconfirmedFlag

        FROM GoodsReceiptLine AS l

        LEFT JOIN GoodsReceipt AS h
            ON l.GoodsReceiptID = h.GoodsReceiptID

        LEFT JOIN vw_inv_item AS i
            ON l.ItemID = i.ItemID

        LEFT JOIN vw_inv_warehouse AS w
            ON h.WarehouseID = w.WarehouseID;

-- VIEW: vw_inv_item
CREATE VIEW "vw_inv_item" AS
SELECT
            ItemID,
            ItemCode,
            ItemName,
            ItemGroup,
            ItemType,
            UnitOfMeasure,
            SupplyMode,
            LifecycleStatus,
            IsActive,

            CAST(
                ROUND(CAST(StandardCost AS REAL) * 100)
                AS INTEGER
            ) AS StandardCostMinor,

            CASE
                WHEN ListPrice IS NULL THEN NULL
                ELSE CAST(
                    ROUND(CAST(ListPrice AS REAL) * 100)
                    AS INTEGER
                )
            END AS ListPriceMinor,

            ProductionLeadTimeDays,

            CASE
                WHEN ItemType IN (
                    'Finished Good',
                    'Purchased Material'
                )
                THEN 1 ELSE 0
            END AS PhysicalInventoryCandidateFlag,

            CASE
                WHEN ItemType = 'Service'
                THEN 1 ELSE 0
            END AS ServiceItemFlag,

            CASE
                WHEN ItemType = 'Capex'
                THEN 1 ELSE 0
            END AS CapitalItemFlag

        FROM Item;

-- VIEW: vw_inv_item_performance
CREATE VIEW "vw_inv_item_performance" AS
WITH movement AS (

            SELECT
                ItemID,
                COUNT(*) AS MovementLines,

                SUM(ProposedInboundQuantity)
                    AS ProposedInboundQuantity,

                SUM(ProposedOutboundQuantity)
                    AS ProposedOutboundQuantity,

                SUM(RecordedReturnQuantity)
                    AS RecordedReturnQuantity

            FROM vw_inv_recorded_movement

            GROUP BY ItemID
        ),

        forecast AS (

            SELECT
                ItemID,
                COUNT(*) AS ForecastGroups,
                SUM(ForecastQuantity) AS ForecastQuantity

            FROM vw_inv_forecast_weekly

            GROUP BY ItemID
        ),

        planning AS (

            SELECT
                ItemID,

                COUNT(*) AS RecommendationRecords,

                SUM(RecordedConvertedFlag)
                    AS ConvertedRecords,

                SUM(
                    CASE
                        WHEN ProjectedAvailableQuantity < 0
                        THEN 1 ELSE 0
                    END
                ) AS NegativeProjectionRecords

            FROM vw_inv_supply_recommendation

            GROUP BY ItemID
        )

        SELECT
            i.ItemID,
            i.ItemName,
            i.ItemGroup,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,

            COALESCE(m.MovementLines, 0)
                AS MovementLines,

            COALESCE(m.ProposedInboundQuantity, 0)
                AS ProposedInboundQuantity,

            COALESCE(m.ProposedOutboundQuantity, 0)
                AS ProposedOutboundQuantity,

            COALESCE(m.RecordedReturnQuantity, 0)
                AS RecordedReturnQuantity,

            COALESCE(f.ForecastGroups, 0)
                AS ForecastGroups,

            f.ForecastQuantity,

            COALESCE(p.RecommendationRecords, 0)
                AS RecommendationRecords,

            COALESCE(p.ConvertedRecords, 0)
                AS ConvertedRecords,

            COALESCE(p.NegativeProjectionRecords, 0)
                AS NegativeProjectionRecords

        FROM vw_inv_item AS i

        LEFT JOIN movement AS m
            ON i.ItemID = m.ItemID

        LEFT JOIN forecast AS f
            ON i.ItemID = f.ItemID

        LEFT JOIN planning AS p
            ON i.ItemID = p.ItemID;

-- VIEW: vw_inv_item_warehouse_movement
CREATE VIEW "vw_inv_item_warehouse_movement" AS
SELECT
            ItemID,
            WarehouseID,
            UnitOfMeasure,

            COUNT(*) AS RecordedMovementLines,

            SUM(ProposedMovementEligibleFlag)
                AS ProposedEligibleLines,

            SUM(ProposedInboundQuantity)
                AS ProposedInboundQuantity,

            SUM(ProposedOutboundQuantity)
                AS ProposedOutboundQuantity,

            SUM(RecordedReturnQuantity)
                AS RecordedReturnQuantity,

            SUM(ProposedInboundQuantity)
            - SUM(ProposedOutboundQuantity)
                AS RecordedNetFlowExcludingReturns,

            SUM(RecordedStandardCostMinor)
                AS GrossRecordedMovementCostMinor

        FROM vw_inv_recorded_movement

        GROUP BY
            ItemID,
            WarehouseID,
            UnitOfMeasure;

-- VIEW: vw_inv_material_issue
CREATE VIEW "vw_inv_material_issue" AS
SELECT
            l.MaterialIssueLineID AS SourceLineID,
            h.MaterialIssueID AS SourceHeaderID,

            'MATERIAL_ISSUE' AS MovementType,
            'OUTBOUND' AS MovementDirection,

            h.IssueDate AS MovementDate,

            SUBSTR(h.IssueDate, 1, 7)
                AS MovementMonth,

            h.WarehouseID,
            l.ItemID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            h.Status AS SourceStatus,

            CAST(l.QuantityIssued AS REAL)
                AS RecordedQuantity,

            CAST(
                ROUND(
                    CAST(l.ExtendedStandardCost AS REAL) * 100
                )
                AS INTEGER
            ) AS RecordedStandardCostMinor,

            CASE
                WHEN h.Status IN ('Issued')
                 AND i.PhysicalInventoryCandidateFlag = 1
                 AND h.MaterialIssueID IS NOT NULL
                 AND w.WarehouseID IS NOT NULL
                 AND i.ItemID IS NOT NULL
                 AND i.UnitOfMeasure IS NOT NULL
                 AND l.QuantityIssued IS NOT NULL
                 AND julianday(h.IssueDate) IS NOT NULL

                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag,

            CASE
                WHEN 'MATERIAL_ISSUE' = 'CUSTOMER_RETURN'
                THEN 1 ELSE 0
            END AS ReturnDispositionUnconfirmedFlag

        FROM MaterialIssueLine AS l

        LEFT JOIN MaterialIssue AS h
            ON l.MaterialIssueID = h.MaterialIssueID

        LEFT JOIN vw_inv_item AS i
            ON l.ItemID = i.ItemID

        LEFT JOIN vw_inv_warehouse AS w
            ON h.WarehouseID = w.WarehouseID;

-- VIEW: vw_inv_material_requirement
CREATE VIEW "vw_inv_material_requirement" AS
SELECT
            m.MaterialRequirementPlanID,
            m.ParentItemID,
            m.ComponentItemID,
            m.WarehouseID,
            i.UnitOfMeasure,
            m.BucketWeekStartDate,
            m.BucketWeekEndDate,
            m.SupplyPlanRecommendationID,

            CAST(m.GrossRequirementQuantity AS REAL)
                AS GrossRequirementQuantity,

            CAST(m.ScheduledSupplyQuantity AS REAL)
                AS ScheduledSupplyQuantity,

            CAST(m.ProjectedAvailableQuantity AS REAL)
                AS ProjectedAvailableQuantity,

            CAST(m.NetRequirementQuantity AS REAL)
                AS NetRequirementQuantity,

            CAST(m.RecommendedOrderQuantity AS REAL)
                AS RecommendedOrderQuantity,

            CASE
                WHEN CAST(m.ProjectedAvailableQuantity AS REAL) < 0
                THEN 1 ELSE 0
            END AS NegativeProjectedAvailabilityFlag

        FROM MaterialRequirementPlan AS m

        LEFT JOIN vw_inv_item AS i
            ON m.ComponentItemID = i.ItemID;

-- VIEW: vw_inv_monthly_movement
CREATE VIEW "vw_inv_monthly_movement" AS
SELECT
            MovementMonth,
            ItemID,
            WarehouseID,
            UnitOfMeasure,
            MovementType,

            COUNT(*) AS RecordedMovementLines,

            SUM(ProposedMovementEligibleFlag)
                AS ProposedEligibleLines,

            SUM(RecordedQuantity)
                AS RecordedQuantity,

            SUM(RecordedStandardCostMinor)
                AS RecordedStandardCostMinor,

            SUM(ProposedInboundQuantity)
                AS ProposedInboundQuantity,

            SUM(ProposedOutboundQuantity)
                AS ProposedOutboundQuantity,

            SUM(RecordedReturnQuantity)
                AS RecordedReturnQuantity

        FROM vw_inv_recorded_movement

        GROUP BY
            MovementMonth,
            ItemID,
            WarehouseID,
            UnitOfMeasure,
            MovementType;

-- VIEW: vw_inv_monthly_performance
CREATE VIEW "vw_inv_monthly_performance" AS
WITH movement AS (

            SELECT
                MovementMonth AS ReportingMonth,

                COUNT(*) AS MovementLines,

                SUM(ProposedMovementEligibleFlag)
                    AS ProposedEligibleLines,

                SUM(
                    CASE WHEN MovementDirection = 'INBOUND'
                         THEN 1 ELSE 0 END
                ) AS InboundLines,

                SUM(
                    CASE WHEN MovementDirection = 'OUTBOUND'
                         THEN 1 ELSE 0 END
                ) AS OutboundLines,

                SUM(
                    CASE
                        WHEN MovementType = 'CUSTOMER_RETURN'
                        THEN 1 ELSE 0
                    END
                ) AS ReturnLines

            FROM vw_inv_recorded_movement

            GROUP BY MovementMonth
        ),

        forecast AS (

            SELECT
                SUBSTR(ForecastWeekStartDate, 1, 7)
                    AS ReportingMonth,

                COUNT(*) AS ForecastGroups

            FROM vw_inv_forecast_weekly

            GROUP BY
                SUBSTR(ForecastWeekStartDate, 1, 7)
        ),

        planning AS (

            SELECT
                SUBSTR(BucketWeekStartDate, 1, 7)
                    AS ReportingMonth,

                COUNT(*) AS RecommendationRecords,

                SUM(RecordedConvertedFlag)
                    AS ConvertedRecords,

                SUM(ExpediteFlag)
                    AS ExpediteRecords,

                SUM(
                    CASE
                        WHEN ProjectedAvailableQuantity < 0
                        THEN 1 ELSE 0
                    END
                ) AS NegativeProjectionRecords

            FROM vw_inv_supply_recommendation

            GROUP BY
                SUBSTR(BucketWeekStartDate, 1, 7)
        ),

        months AS (

            SELECT ReportingMonth FROM movement

            UNION

            SELECT ReportingMonth FROM forecast

            UNION

            SELECT ReportingMonth FROM planning
        )

        SELECT
            k.ReportingMonth,

            COALESCE(m.MovementLines, 0)
                AS MovementLines,

            COALESCE(m.ProposedEligibleLines, 0)
                AS ProposedEligibleLines,

            COALESCE(m.InboundLines, 0)
                AS InboundLines,

            COALESCE(m.OutboundLines, 0)
                AS OutboundLines,

            COALESCE(m.ReturnLines, 0)
                AS ReturnLines,

            COALESCE(f.ForecastGroups, 0)
                AS ForecastGroups,

            COALESCE(p.RecommendationRecords, 0)
                AS RecommendationRecords,

            COALESCE(p.ConvertedRecords, 0)
                AS ConvertedRecords,

            COALESCE(p.ExpediteRecords, 0)
                AS ExpediteRecords,

            COALESCE(p.NegativeProjectionRecords, 0)
                AS NegativeProjectionRecords,

            CASE
                WHEN p.RecommendationRecords > 0

                THEN 1.0 * p.ConvertedRecords
                     / p.RecommendationRecords

                ELSE NULL
            END AS RecordedConversionRate

        FROM months AS k

        LEFT JOIN movement AS m
            ON k.ReportingMonth = m.ReportingMonth

        LEFT JOIN forecast AS f
            ON k.ReportingMonth = f.ReportingMonth

        LEFT JOIN planning AS p
            ON k.ReportingMonth = p.ReportingMonth;

-- VIEW: vw_inv_planning_performance
CREATE VIEW "vw_inv_planning_performance" AS
WITH forecast AS (

            SELECT
                ItemID,
                WarehouseID,
                ForecastWeekStartDate AS PlanningWeek,
                COUNT(*) AS ForecastGroups,
                SUM(ForecastQuantity) AS ForecastQuantity

            FROM vw_inv_forecast_weekly

            GROUP BY
                ItemID,
                WarehouseID,
                ForecastWeekStartDate
        ),

        recommendation AS (

            SELECT
                ItemID,
                WarehouseID,
                BucketWeekStartDate AS PlanningWeek,

                COUNT(*) AS RecommendationRecords,

                SUM(RecordedConvertedFlag)
                    AS ConvertedRecords,

                SUM(ExpediteFlag)
                    AS ExpediteRecords,

                SUM(
                    CASE
                        WHEN ProjectedAvailableQuantity < 0
                        THEN 1 ELSE 0
                    END
                ) AS NegativeProjectionRecords

            FROM vw_inv_supply_recommendation

            GROUP BY
                ItemID,
                WarehouseID,
                BucketWeekStartDate
        ),

        keys AS (

            SELECT
                ItemID,
                WarehouseID,
                PlanningWeek
            FROM forecast

            UNION

            SELECT
                ItemID,
                WarehouseID,
                PlanningWeek
            FROM recommendation
        )

        SELECT
            k.ItemID,
            k.WarehouseID,
            k.PlanningWeek,
            i.UnitOfMeasure,

            COALESCE(f.ForecastGroups, 0)
                AS ForecastGroups,

            f.ForecastQuantity,

            COALESCE(r.RecommendationRecords, 0)
                AS RecommendationRecords,

            COALESCE(r.ConvertedRecords, 0)
                AS ConvertedRecords,

            COALESCE(r.ExpediteRecords, 0)
                AS ExpediteRecords,

            COALESCE(r.NegativeProjectionRecords, 0)
                AS NegativeProjectionRecords,

            CASE
                WHEN r.RecommendationRecords > 0

                THEN 1.0 * r.ConvertedRecords
                     / r.RecommendationRecords

                ELSE NULL
            END AS RecordedConversionRate

        FROM keys AS k

        LEFT JOIN forecast AS f
            ON k.ItemID = f.ItemID
           AND k.WarehouseID = f.WarehouseID
           AND k.PlanningWeek = f.PlanningWeek

        LEFT JOIN recommendation AS r
            ON k.ItemID = r.ItemID
           AND k.WarehouseID = r.WarehouseID
           AND k.PlanningWeek = r.PlanningWeek

        LEFT JOIN vw_inv_item AS i
            ON k.ItemID = i.ItemID;

-- VIEW: vw_inv_policy
CREATE VIEW "vw_inv_policy" AS
SELECT
            p.InventoryPolicyID,
            p.ItemID,
            p.WarehouseID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            p.PlanningGroup,
            p.PolicyType,

            CAST(p.SafetyStockQuantity AS REAL)
                AS SafetyStockQuantity,

            CAST(p.ReorderPointQuantity AS REAL)
                AS ReorderPointQuantity,

            CAST(p.ReorderQuantity AS REAL)
                AS ReorderQuantity,

            p.TargetDaysSupply,
            p.PlanningLeadTimeDays,
            p.PlannerEmployeeID,
            p.BuyerEmployeeID,
            p.EffectiveStartDate,
            p.EffectiveEndDate,
            p.IsActive,

            CASE
                WHEN CAST(p.ReorderPointQuantity AS REAL)
                   < CAST(p.SafetyStockQuantity AS REAL)
                THEN 1 ELSE 0
            END AS ReorderBelowSafetyFlag

        FROM InventoryPolicy AS p

        LEFT JOIN vw_inv_item AS i
            ON p.ItemID = i.ItemID;

-- VIEW: vw_inv_policy_coverage
CREATE VIEW "vw_inv_policy_coverage" AS
WITH policy_counts AS (

            SELECT
                ItemID,
                WarehouseID,
                COUNT(*) AS PolicyRecords,

                SUM(
                    CASE WHEN IsActive = 1
                         THEN 1 ELSE 0 END
                ) AS ActivePolicyRecords

            FROM vw_inv_policy

            GROUP BY ItemID, WarehouseID
        )

        SELECT
            i.ItemID,
            w.WarehouseID,
            i.ItemType,
            i.UnitOfMeasure,
            i.IsActive AS ItemIsActive,
            i.PhysicalInventoryCandidateFlag,

            COALESCE(p.PolicyRecords, 0)
                AS PolicyRecords,

            COALESCE(p.ActivePolicyRecords, 0)
                AS ActivePolicyRecords,

            CASE
                WHEN COALESCE(p.ActivePolicyRecords, 0) > 0
                THEN 1 ELSE 0
            END AS ActivePolicyPresentFlag,

            CASE
                WHEN i.IsActive = 1
                 AND i.PhysicalInventoryCandidateFlag = 1
                THEN 1 ELSE 0
            END AS ProposedCoverageDenominatorFlag

        FROM vw_inv_item AS i

        CROSS JOIN vw_inv_warehouse AS w

        LEFT JOIN policy_counts AS p
            ON i.ItemID = p.ItemID
           AND w.WarehouseID = p.WarehouseID;

-- VIEW: vw_inv_policy_risk
CREATE VIEW "vw_inv_policy_risk" AS
SELECT
            s.SupplyPlanRecommendationID,
            s.ItemID,
            s.WarehouseID,
            s.UnitOfMeasure,
            s.BucketWeekStartDate,
            s.RecommendationStatus,
            s.ProjectedAvailableQuantity,
            p.InventoryPolicyID,
            p.SafetyStockQuantity,
            p.ReorderPointQuantity,

            CASE
                WHEN p.InventoryPolicyID IS NOT NULL
                THEN 1 ELSE 0
            END AS EffectivePolicyMatchFlag,

            CASE
                WHEN p.InventoryPolicyID IS NULL
                  OR s.ProjectedAvailableQuantity IS NULL
                  OR p.SafetyStockQuantity IS NULL
                THEN NULL

                WHEN s.ProjectedAvailableQuantity
                   < p.SafetyStockQuantity
                THEN 1 ELSE 0
            END AS ProjectedBelowSafetyStockFlag,

            CASE
                WHEN p.InventoryPolicyID IS NULL
                  OR s.ProjectedAvailableQuantity IS NULL
                  OR p.ReorderPointQuantity IS NULL
                THEN NULL

                WHEN s.ProjectedAvailableQuantity
                   < p.ReorderPointQuantity
                THEN 1 ELSE 0
            END AS ProjectedBelowReorderPointFlag

        FROM vw_inv_supply_recommendation AS s

        LEFT JOIN vw_inv_policy AS p
            ON s.ItemID = p.ItemID
           AND s.WarehouseID = p.WarehouseID

           AND date(s.BucketWeekStartDate)
               >= date(p.EffectiveStartDate)

           AND (
                p.EffectiveEndDate IS NULL
                OR TRIM(p.EffectiveEndDate) = ''

                OR date(s.BucketWeekStartDate)
                   <= date(p.EffectiveEndDate)
           );

-- VIEW: vw_inv_production_receipt
CREATE VIEW "vw_inv_production_receipt" AS
SELECT
            l.ProductionCompletionLineID AS SourceLineID,
            h.ProductionCompletionID AS SourceHeaderID,

            'PRODUCTION_RECEIPT' AS MovementType,
            'INBOUND' AS MovementDirection,

            h.CompletionDate AS MovementDate,

            SUBSTR(h.CompletionDate, 1, 7)
                AS MovementMonth,

            h.WarehouseID,
            l.ItemID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            h.Status AS SourceStatus,

            CAST(l.QuantityCompleted AS REAL)
                AS RecordedQuantity,

            CAST(
                ROUND(
                    CAST(l.ExtendedStandardTotalCost AS REAL) * 100
                )
                AS INTEGER
            ) AS RecordedStandardCostMinor,

            CASE
                WHEN h.Status IN ('Completed')
                 AND i.PhysicalInventoryCandidateFlag = 1
                 AND h.ProductionCompletionID IS NOT NULL
                 AND w.WarehouseID IS NOT NULL
                 AND i.ItemID IS NOT NULL
                 AND i.UnitOfMeasure IS NOT NULL
                 AND l.QuantityCompleted IS NOT NULL
                 AND julianday(h.CompletionDate) IS NOT NULL

                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag,

            CASE
                WHEN 'PRODUCTION_RECEIPT' = 'CUSTOMER_RETURN'
                THEN 1 ELSE 0
            END AS ReturnDispositionUnconfirmedFlag

        FROM ProductionCompletionLine AS l

        LEFT JOIN ProductionCompletion AS h
            ON l.ProductionCompletionID = h.ProductionCompletionID

        LEFT JOIN vw_inv_item AS i
            ON l.ItemID = i.ItemID

        LEFT JOIN vw_inv_warehouse AS w
            ON h.WarehouseID = w.WarehouseID;

-- VIEW: vw_inv_projected_shortage
CREATE VIEW "vw_inv_projected_shortage" AS
SELECT
            SupplyPlanRecommendationID,
            ItemID,
            WarehouseID,
            UnitOfMeasure,
            BucketWeekStartDate,
            RecommendationStatus,
            PhysicalInventoryCandidateFlag,
            ProjectedAvailableQuantity,
            NetRequirementQuantity,

            CASE
                WHEN ProjectedAvailableQuantity < 0
                THEN 1 ELSE 0
            END AS NegativeProjectedAvailabilityFlag,

            CASE
                WHEN NetRequirementQuantity > 0
                THEN 1 ELSE 0
            END AS PositiveNetRequirementFlag,

            CASE
                WHEN ProjectedAvailableQuantity IS NULL
                THEN NULL
                WHEN ProjectedAvailableQuantity < 0
                THEN -ProjectedAvailableQuantity
                ELSE 0
            END AS ProjectedShortageQuantity

        FROM vw_inv_supply_recommendation;

-- VIEW: vw_inv_recommendation_conversion
CREATE VIEW "vw_inv_recommendation_conversion" AS
WITH requisition_links AS (

            SELECT
                SupplyPlanRecommendationID,
                COUNT(*) AS LinkedRequisitionRecords

            FROM PurchaseRequisition

            WHERE SupplyPlanRecommendationID IS NOT NULL

            GROUP BY SupplyPlanRecommendationID
        ),

        work_order_links AS (

            SELECT
                SupplyPlanRecommendationID,
                COUNT(*) AS LinkedWorkOrderRecords

            FROM WorkOrder

            WHERE SupplyPlanRecommendationID IS NOT NULL

            GROUP BY SupplyPlanRecommendationID
        )

        SELECT
            s.SupplyPlanRecommendationID,
            s.ItemID,
            s.WarehouseID,
            s.RecommendationType,
            s.RecommendationStatus,
            s.ConvertedDocumentType,
            s.ConvertedDocumentID,
            s.RecordedConvertedFlag,

            CASE
                WHEN r.RequisitionID IS NOT NULL
                  OR w.WorkOrderID IS NOT NULL
                THEN 1 ELSE 0
            END AS TypedDocumentMatchFlag,

            CASE
                WHEN r.SupplyPlanRecommendationID =
                     s.SupplyPlanRecommendationID

                  OR w.SupplyPlanRecommendationID =
                     s.SupplyPlanRecommendationID

                THEN 1 ELSE 0
            END AS ReverseReferenceMatchFlag,

            COALESCE(rl.LinkedRequisitionRecords, 0)
                AS LinkedRequisitionRecords,

            COALESCE(wl.LinkedWorkOrderRecords, 0)
                AS LinkedWorkOrderRecords,

            CASE
                WHEN s.RecordedConvertedFlag = 1
                 AND (
                    r.SupplyPlanRecommendationID =
                    s.SupplyPlanRecommendationID

                    OR w.SupplyPlanRecommendationID =
                    s.SupplyPlanRecommendationID
                 )
                THEN 1 ELSE 0
            END AS TechnicallyLinkedConversionFlag

        FROM vw_inv_supply_recommendation AS s

        LEFT JOIN PurchaseRequisition AS r
            ON s.ConvertedDocumentType = 'PurchaseRequisition'
           AND s.ConvertedDocumentID = r.RequisitionID

        LEFT JOIN WorkOrder AS w
            ON s.ConvertedDocumentType = 'WorkOrder'
           AND s.ConvertedDocumentID = w.WorkOrderID

        LEFT JOIN requisition_links AS rl
            ON s.SupplyPlanRecommendationID =
               rl.SupplyPlanRecommendationID

        LEFT JOIN work_order_links AS wl
            ON s.SupplyPlanRecommendationID =
               wl.SupplyPlanRecommendationID;

-- VIEW: vw_inv_recorded_movement
CREATE VIEW "vw_inv_recorded_movement" AS
SELECT
            MovementType || ':' || SourceLineID
                AS MovementEventID,

            movement.*,

            CASE
                WHEN ProposedMovementEligibleFlag = 1
                 AND MovementDirection = 'INBOUND'
                THEN RecordedQuantity
                ELSE 0
            END AS ProposedInboundQuantity,

            CASE
                WHEN ProposedMovementEligibleFlag = 1
                 AND MovementDirection = 'OUTBOUND'
                THEN RecordedQuantity
                ELSE 0
            END AS ProposedOutboundQuantity,

            CASE
                WHEN ProposedMovementEligibleFlag = 1
                 AND MovementDirection = 'RETURN_UNCONFIRMED'
                THEN RecordedQuantity
                ELSE 0
            END AS RecordedReturnQuantity

        FROM (
            SELECT * FROM vw_inv_goods_receipt_line
UNION ALL
SELECT * FROM vw_inv_production_receipt
UNION ALL
SELECT * FROM vw_inv_material_issue
UNION ALL
SELECT * FROM vw_inv_shipment
UNION ALL
SELECT * FROM vw_inv_sales_return
        ) AS movement;

-- VIEW: vw_inv_replenishment_priority
CREATE VIEW "vw_inv_replenishment_priority" AS
SELECT
            SupplyPlanRecommendationID,
            ItemID,
            WarehouseID,
            UnitOfMeasure,
            RecommendationDate,
            RecommendationType,
            RecommendationStatus,
            PriorityCode,
            RecommendedOrderQuantity,
            NeedByDate,
            ReleaseByDate,
            ExpediteFlag,

            CASE
                WHEN RecommendationStatus = 'Planned'
                THEN 1 ELSE 0
            END AS PlannedRecommendationFlag,

            CASE
                WHEN RecommendationStatus = 'Planned'
                 AND ExpediteFlag = 1
                THEN 1 ELSE 0
            END AS PlannedExpediteFlag,

            CASE
                WHEN julianday(NeedByDate) IS NULL
                  OR julianday(ReleaseByDate) IS NULL
                THEN NULL

                ELSE CAST(
                    julianday(NeedByDate)
                    - julianday(ReleaseByDate)
                    AS INTEGER
                )
            END AS PlannedReleaseLeadDays

        FROM vw_inv_supply_recommendation;

-- VIEW: vw_inv_sales_return
CREATE VIEW "vw_inv_sales_return" AS
SELECT
            l.SalesReturnLineID AS SourceLineID,
            h.SalesReturnID AS SourceHeaderID,

            'CUSTOMER_RETURN' AS MovementType,
            'RETURN_UNCONFIRMED' AS MovementDirection,

            h.ReturnDate AS MovementDate,

            SUBSTR(h.ReturnDate, 1, 7)
                AS MovementMonth,

            h.WarehouseID,
            l.ItemID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            h.Status AS SourceStatus,

            CAST(l.QuantityReturned AS REAL)
                AS RecordedQuantity,

            CAST(
                ROUND(
                    CAST(l.ExtendedStandardCost AS REAL) * 100
                )
                AS INTEGER
            ) AS RecordedStandardCostMinor,

            CASE
                WHEN h.Status IN ('Credited', 'Refunded')
                 AND i.PhysicalInventoryCandidateFlag = 1
                 AND h.SalesReturnID IS NOT NULL
                 AND w.WarehouseID IS NOT NULL
                 AND i.ItemID IS NOT NULL
                 AND i.UnitOfMeasure IS NOT NULL
                 AND l.QuantityReturned IS NOT NULL
                 AND julianday(h.ReturnDate) IS NOT NULL

                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag,

            CASE
                WHEN 'CUSTOMER_RETURN' = 'CUSTOMER_RETURN'
                THEN 1 ELSE 0
            END AS ReturnDispositionUnconfirmedFlag

        FROM SalesReturnLine AS l

        LEFT JOIN SalesReturn AS h
            ON l.SalesReturnID = h.SalesReturnID

        LEFT JOIN vw_inv_item AS i
            ON l.ItemID = i.ItemID

        LEFT JOIN vw_inv_warehouse AS w
            ON h.WarehouseID = w.WarehouseID;

-- VIEW: vw_inv_shipment
CREATE VIEW "vw_inv_shipment" AS
SELECT
            l.ShipmentLineID AS SourceLineID,
            h.ShipmentID AS SourceHeaderID,

            'CUSTOMER_SHIPMENT' AS MovementType,
            'OUTBOUND' AS MovementDirection,

            h.ShipmentDate AS MovementDate,

            SUBSTR(h.ShipmentDate, 1, 7)
                AS MovementMonth,

            h.WarehouseID,
            l.ItemID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            h.Status AS SourceStatus,

            CAST(l.QuantityShipped AS REAL)
                AS RecordedQuantity,

            CAST(
                ROUND(
                    CAST(l.ExtendedStandardCost AS REAL) * 100
                )
                AS INTEGER
            ) AS RecordedStandardCostMinor,

            CASE
                WHEN h.Status IN ('Delivered', 'In Transit')
                 AND i.PhysicalInventoryCandidateFlag = 1
                 AND h.ShipmentID IS NOT NULL
                 AND w.WarehouseID IS NOT NULL
                 AND i.ItemID IS NOT NULL
                 AND i.UnitOfMeasure IS NOT NULL
                 AND l.QuantityShipped IS NOT NULL
                 AND julianday(h.ShipmentDate) IS NOT NULL

                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag,

            CASE
                WHEN 'CUSTOMER_SHIPMENT' = 'CUSTOMER_RETURN'
                THEN 1 ELSE 0
            END AS ReturnDispositionUnconfirmedFlag

        FROM ShipmentLine AS l

        LEFT JOIN Shipment AS h
            ON l.ShipmentID = h.ShipmentID

        LEFT JOIN vw_inv_item AS i
            ON l.ItemID = i.ItemID

        LEFT JOIN vw_inv_warehouse AS w
            ON h.WarehouseID = w.WarehouseID;

-- VIEW: vw_inv_supply_recommendation
CREATE VIEW "vw_inv_supply_recommendation" AS
SELECT
            s.SupplyPlanRecommendationID,
            s.ItemID,
            s.WarehouseID,
            i.UnitOfMeasure,
            i.ItemType,
            i.PhysicalInventoryCandidateFlag,
            s.RecommendationDate,
            s.BucketWeekStartDate,
            s.BucketWeekEndDate,
            s.RecommendationType,
            s.PriorityCode,
            s.SupplyMode,

            CAST(s.GrossRequirementQuantity AS REAL)
                AS GrossRequirementQuantity,

            CAST(s.ProjectedAvailableQuantity AS REAL)
                AS ProjectedAvailableQuantity,

            CAST(s.NetRequirementQuantity AS REAL)
                AS NetRequirementQuantity,

            CAST(s.RecommendedOrderQuantity AS REAL)
                AS RecommendedOrderQuantity,

            s.NeedByDate,
            s.ReleaseByDate,
            s.RecommendationStatus,
            s.DriverType,
            s.PlannerEmployeeID,
            s.ConvertedDocumentType,
            s.ConvertedDocumentID,

            CASE
                WHEN s.RecommendationStatus = 'Converted'
                THEN 1 ELSE 0
            END AS RecordedConvertedFlag,

            CASE
                WHEN s.PriorityCode = 'Expedite'
                THEN 1 ELSE 0
            END AS ExpediteFlag

        FROM SupplyPlanRecommendation AS s

        LEFT JOIN vw_inv_item AS i
            ON s.ItemID = i.ItemID;

-- VIEW: vw_inv_warehouse
CREATE VIEW "vw_inv_warehouse" AS
SELECT
            WarehouseID,
            WarehouseName,
            Address,
            City,
            State,
            ManagerID
        FROM Warehouse;

-- VIEW: vw_inv_warehouse_performance
CREATE VIEW "vw_inv_warehouse_performance" AS
WITH movement AS (

            SELECT
                WarehouseID,

                COUNT(*) AS MovementLines,

                COUNT(DISTINCT ItemID)
                    AS DistinctMovementItems,

                SUM(ProposedMovementEligibleFlag)
                    AS ProposedEligibleLines,

                SUM(
                    CASE WHEN MovementDirection = 'INBOUND'
                         THEN 1 ELSE 0 END
                ) AS InboundLines,

                SUM(
                    CASE WHEN MovementDirection = 'OUTBOUND'
                         THEN 1 ELSE 0 END
                ) AS OutboundLines,

                SUM(
                    CASE
                        WHEN MovementType = 'CUSTOMER_RETURN'
                        THEN 1 ELSE 0
                    END
                ) AS ReturnLines

            FROM vw_inv_recorded_movement

            GROUP BY WarehouseID
        ),

        policy AS (

            SELECT
                WarehouseID,

                SUM(ProposedCoverageDenominatorFlag)
                    AS CandidateCoverageCombinations,

                SUM(
                    CASE
                        WHEN ProposedCoverageDenominatorFlag = 1
                         AND ActivePolicyPresentFlag = 1
                        THEN 1 ELSE 0
                    END
                ) AS CoveredCandidateCombinations

            FROM vw_inv_policy_coverage

            GROUP BY WarehouseID
        )

        SELECT
            w.WarehouseID,
            w.WarehouseName,

            COALESCE(m.MovementLines, 0)
                AS MovementLines,

            COALESCE(m.DistinctMovementItems, 0)
                AS DistinctMovementItems,

            COALESCE(m.ProposedEligibleLines, 0)
                AS ProposedEligibleLines,

            COALESCE(m.InboundLines, 0)
                AS InboundLines,

            COALESCE(m.OutboundLines, 0)
                AS OutboundLines,

            COALESCE(m.ReturnLines, 0)
                AS ReturnLines,

            COALESCE(p.CandidateCoverageCombinations, 0)
                AS CandidateCoverageCombinations,

            COALESCE(p.CoveredCandidateCombinations, 0)
                AS CoveredCandidateCombinations,

            CASE
                WHEN p.CandidateCoverageCombinations > 0

                THEN 1.0 * p.CoveredCandidateCombinations
                     / p.CandidateCoverageCombinations

                ELSE NULL
            END AS ProposedPolicyCoverageRate

        FROM vw_inv_warehouse AS w

        LEFT JOIN movement AS m
            ON w.WarehouseID = m.WarehouseID

        LEFT JOIN policy AS p
            ON w.WarehouseID = p.WarehouseID;

-- VIEW: vw_mfg_bom_component
CREATE VIEW "vw_mfg_bom_component" AS
SELECT
            l.BOMLineID,
            l.BOMID,
            h.ParentItemID,
            l.ComponentItemID,
            l.LineNumber,
            CAST(l.QuantityPerUnit AS REAL)
                AS QuantityPerUnit,
            CAST(l.ScrapFactorPct AS REAL)
                AS RecordedScrapFactor,
            h.StandardBatchQuantity,
            h.EffectiveStartDate,
            h.EffectiveEndDate,
            h.Status AS BOMStatus,
            0 AS StandardConsumptionApproved
        FROM BillOfMaterialLine l
        LEFT JOIN vw_mfg_bom_header h
            ON l.BOMID = h.BOMID;

-- VIEW: vw_mfg_bom_header
CREATE VIEW "vw_mfg_bom_header" AS
SELECT
            BOMID,
            ParentItemID,
            VersionNumber,
            EffectiveStartDate,
            EffectiveEndDate,
            Status,
            CAST(StandardBatchQuantity AS REAL)
                AS StandardBatchQuantity
        FROM BillOfMaterial;

-- VIEW: vw_mfg_completion_header
CREATE VIEW "vw_mfg_completion_header" AS
SELECT
            ProductionCompletionID,
            CompletionNumber,
            WorkOrderID,
            CompletionDate,
            WarehouseID,
            ReceivedByEmployeeID,
            Status
        FROM ProductionCompletion;

-- VIEW: vw_mfg_completion_line
CREATE VIEW "vw_mfg_completion_line" AS
SELECT
            l.ProductionCompletionLineID,
            l.ProductionCompletionID,
            h.WorkOrderID,
            h.CompletionDate,
            h.Status AS CompletionStatus,
            l.LineNumber,
            l.ItemID,
            CAST(l.QuantityCompleted AS REAL)
                AS QuantityCompleted,

            CASE WHEN l.ExtendedStandardMaterialCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardMaterialCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS MaterialCostMinor,

            CASE WHEN l.ExtendedStandardDirectLaborCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardDirectLaborCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS DirectLaborCostMinor,

            CASE WHEN l.ExtendedStandardVariableOverheadCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardVariableOverheadCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS VariableOverheadCostMinor,

            CASE WHEN l.ExtendedStandardFixedOverheadCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardFixedOverheadCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS FixedOverheadCostMinor,

            CASE WHEN l.ExtendedStandardConversionCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardConversionCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS ConversionCostMinor,

            CASE WHEN l.ExtendedStandardTotalCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardTotalCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS TotalCostMinor

        FROM ProductionCompletionLine l
        LEFT JOIN vw_mfg_completion_header h
            ON l.ProductionCompletionID =
               h.ProductionCompletionID;

-- VIEW: vw_mfg_cost_variance
CREATE VIEW "vw_mfg_cost_variance" AS
SELECT
            *,

            DirectLaborVarianceMinor
                + OverheadVarianceMinor
                AS CalculatedConversionVarianceMinor,

            MaterialVarianceMinor
                + ConversionVarianceMinor
                AS CalculatedTotalVarianceMinor,

            ConversionVarianceMinor
                - DirectLaborVarianceMinor
                - OverheadVarianceMinor
                AS ConversionEquationDifferenceMinor,

            TotalVarianceMinor
                - MaterialVarianceMinor
                - ConversionVarianceMinor
                AS TotalEquationDifferenceMinor,

            0 AS VarianceSignApproved

        FROM vw_mfg_work_order_close;

-- VIEW: vw_mfg_daily_capacity
CREATE VIEW "vw_mfg_daily_capacity" AS
WITH calendar AS (
            SELECT
                WorkCenterID,
                date(CalendarDate) AS CalendarDate,
                COUNT(*) AS CalendarRecords,
                SUM(
            CAST(
                ROUND(
                    CAST(AvailableHours AS REAL) * 100,
                    0
                ) AS INTEGER
            )
        )
                    AS AvailableHours
            FROM WorkCenterCalendar
            GROUP BY WorkCenterID, date(CalendarDate)
        ),
        schedule AS (
            SELECT
                WorkCenterID,
                date(ScheduleDate) AS CalendarDate,
                COUNT(*) AS ScheduleRecords,
                SUM(
            CAST(
                ROUND(ScheduledHours * 100, 0)
                AS INTEGER
            )
        ) AS ScheduledHours,
                MIN(WorkCenterConsistent)
                    AS WorkCenterConsistent
            FROM vw_mfg_operation_schedule
            GROUP BY WorkCenterID, date(ScheduleDate)
        ),
        day_keys AS (
            SELECT WorkCenterID, CalendarDate
            FROM calendar

            UNION

            SELECT WorkCenterID, CalendarDate
            FROM schedule
        ),
        daily AS (
            SELECT
                k.WorkCenterID,
                k.CalendarDate,
                COALESCE(c.CalendarRecords, 0)
                    AS CalendarRecords,
                COALESCE(s.ScheduleRecords, 0)
                    AS ScheduleRecords,
                c.AvailableHours,
                COALESCE(s.ScheduledHours, 0)
                    AS ScheduledHours,
                COALESCE(s.WorkCenterConsistent, 1)
                    AS WorkCenterConsistent,

                CASE
                    WHEN c.CalendarRecords = 1
                     AND c.AvailableHours >= 0
                     AND COALESCE(s.ScheduledHours, 0) >= 0
                     AND COALESCE(
                         s.WorkCenterConsistent, 1
                     ) = 1
                    THEN 1 ELSE 0
                END AS CapacityEligible

            FROM day_keys k

            LEFT JOIN calendar c
                ON k.WorkCenterID = c.WorkCenterID
               AND k.CalendarDate = c.CalendarDate

            LEFT JOIN schedule s
                ON k.WorkCenterID = s.WorkCenterID
               AND k.CalendarDate = s.CalendarDate
        )
        SELECT
            WorkCenterID,
            CalendarDate,
            CalendarRecords,
            ScheduleRecords,
            AvailableHours / 100.0 AS AvailableHours,
            ScheduledHours / 100.0 AS ScheduledHours,
            WorkCenterConsistent,
            CapacityEligible,

            CASE
                WHEN CapacityEligible = 1
                 AND AvailableHours > 0
                THEN 100.0 * ScheduledHours
                    / AvailableHours
            END AS ScheduledLoadPct,

            CASE
                WHEN CapacityEligible = 1
                 AND ScheduledHours > AvailableHours
                THEN 1 ELSE 0
            END AS Overloaded,

            CASE
                WHEN CapacityEligible = 1
                THEN MAX(
            ScheduledHours - AvailableHours, 0
        ) / 100.0
            END AS OverloadHours

        FROM daily;

-- VIEW: vw_mfg_item_performance
CREATE VIEW "vw_mfg_item_performance" AS
SELECT
            a.ItemID,
            COUNT(*) AS WorkOrders,

            SUM(
                CASE WHEN a.PlannedQuantity > 0
                THEN 1 ELSE 0 END
            ) AS EligibleWorkOrders,

            SUM(
                CASE WHEN a.PlannedQuantity > 0
                THEN a.PlannedQuantity END
            ) AS PlannedQuantity,

            SUM(
                CASE WHEN a.PlannedQuantity > 0
                THEN a.RecordedCompletedQuantity END
            ) AS RecordedCompletedQuantity,

            SUM(a.MeetsPlannedQuantity)
                AS FullyProducedOrders,

            SUM(
                CASE WHEN a.QuantityStatus = 'PARTIAL'
                THEN 1 ELSE 0 END
            ) AS PartialOrders,

            SUM(
                CASE WHEN a.QuantityStatus = 'NO_COMPLETION'
                THEN 1 ELSE 0 END
            ) AS NoCompletionOrders,

            CASE
                WHEN SUM(
                    CASE WHEN a.PlannedQuantity > 0
                    THEN a.PlannedQuantity END
                ) > 0

                THEN 100.0 * SUM(
                    CASE WHEN a.PlannedQuantity > 0
                    THEN a.RecordedCompletedQuantity END
                ) / SUM(
                    CASE WHEN a.PlannedQuantity > 0
                    THEN a.PlannedQuantity END
                )
            END AS ProductionAttainmentPct,

            SUM(s.ScheduleEligible)
                AS ScheduleEligibleOrders,

            SUM(s.OnTimeCompletion)
                AS OnTimeCompletedOrders,

            CASE
                WHEN SUM(s.ScheduleEligible) > 0
                THEN 100.0 * SUM(s.OnTimeCompletion)
                    / SUM(s.ScheduleEligible)
            END AS OnTimeCompletionPct

        FROM vw_mfg_production_attainment a

        LEFT JOIN vw_mfg_schedule_performance s
            ON a.WorkOrderID = s.WorkOrderID

        GROUP BY a.ItemID;

-- VIEW: vw_mfg_labor_entry
CREATE VIEW "vw_mfg_labor_entry" AS
SELECT
            LaborTimeEntryID,
            PayrollPeriodID,
            EmployeeID,
            WorkOrderID,
            WorkOrderOperationID,
            TimeClockEntryID,
            WorkDate,
            LaborType,

            CAST(RegularHours AS REAL)
                AS RegularHours,

            CAST(OvertimeHours AS REAL)
                AS OvertimeHours,

            CASE
                WHEN RegularHours IS NOT NULL
                 AND OvertimeHours IS NOT NULL
                THEN CAST(RegularHours AS REAL)
                   + CAST(OvertimeHours AS REAL)
            END AS TotalHours,

            CASE WHEN HourlyRateUsed IS NULL THEN NULL ELSE CAST(ROUND(CAST(HourlyRateUsed AS REAL) * 100.0, 0) AS INTEGER) END
                AS HourlyRateMinor,

            CASE WHEN ExtendedLaborCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(ExtendedLaborCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS RecordedLaborCostMinor,

            ApprovedByEmployeeID,
            ApprovedDate,

            CASE
                WHEN WorkOrderID IS NULL
                  OR TRIM(WorkOrderID) = ''
                THEN 'UNASSIGNED'
                ELSE 'ASSIGNED'
            END AS WorkOrderAssignment,

            0 AS OperationLinkApproved

        FROM LaborTimeEntry;

-- VIEW: vw_mfg_labor_order
CREATE VIEW "vw_mfg_labor_order" AS
SELECT
            l.WorkOrderID,
            w.ItemID,
            COUNT(*) AS LaborEntries,
            SUM(l.RegularHours) AS RegularHours,
            SUM(l.OvertimeHours) AS OvertimeHours,
            SUM(l.TotalHours) AS TotalHours,
            SUM(l.RecordedLaborCostMinor)
                AS RecordedLaborCostMinor,

            SUM(
                CASE WHEN l.TotalHours IS NULL
                THEN 1 ELSE 0 END
            ) AS IncompleteHourEntries,

            CASE
                WHEN SUM(l.TotalHours) > 0
                THEN 100.0 * SUM(l.OvertimeHours)
                    / SUM(l.TotalHours)
            END AS OvertimeSharePct

        FROM vw_mfg_labor_entry l
        INNER JOIN vw_mfg_work_order w
            ON l.WorkOrderID = w.WorkOrderID

        WHERE l.WorkOrderAssignment = 'ASSIGNED'

        GROUP BY
            l.WorkOrderID,
            w.ItemID;

-- VIEW: vw_mfg_material_component
CREATE VIEW "vw_mfg_material_component" AS
SELECT
            WorkOrderID,
            ItemID,
            BOMLineID,
            COUNT(*) AS MaterialIssueLines,
            SUM(QuantityIssued)
                AS RecordedQuantityIssued,
            SUM(RecordedStandardCostMinor)
                AS RecordedStandardCostMinor,
            MIN(ComponentMatchesBOM)
                AS ComponentMatchesBOM,
            0 AS MaterialConsumptionEfficiencyApproved

        FROM vw_mfg_material_issue_line

        GROUP BY
            WorkOrderID,
            ItemID,
            BOMLineID;

-- VIEW: vw_mfg_material_issue_header
CREATE VIEW "vw_mfg_material_issue_header" AS
SELECT
            MaterialIssueID,
            IssueNumber,
            WorkOrderID,
            IssueDate,
            WarehouseID,
            IssuedByEmployeeID,
            Status
        FROM MaterialIssue;

-- VIEW: vw_mfg_material_issue_line
CREATE VIEW "vw_mfg_material_issue_line" AS
SELECT
            l.MaterialIssueLineID,
            l.MaterialIssueID,
            h.WorkOrderID,
            h.IssueDate,
            h.Status AS IssueStatus,
            l.BOMLineID,
            l.LineNumber,
            l.ItemID,

            CAST(l.QuantityIssued AS REAL)
                AS QuantityIssued,

            CASE WHEN l.ExtendedStandardCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS RecordedStandardCostMinor,

            b.BOMID,
            b.ComponentItemID AS BOMComponentItemID,

            CASE
                WHEN b.BOMLineID IS NOT NULL
                 AND l.ItemID = b.ComponentItemID
                THEN 1 ELSE 0
            END AS ComponentMatchesBOM,

            0 AS ActualConsumptionApproved

        FROM MaterialIssueLine l

        LEFT JOIN vw_mfg_material_issue_header h
            ON l.MaterialIssueID = h.MaterialIssueID

        LEFT JOIN vw_mfg_bom_component b
            ON l.BOMLineID = b.BOMLineID;

-- VIEW: vw_mfg_monthly_performance
CREATE VIEW "vw_mfg_monthly_performance" AS
WITH releases AS (
            SELECT
                strftime('%Y-%m', ReleasedDate)
                    AS Period,
                COUNT(*) AS ReleasedWorkOrders
            FROM vw_mfg_work_order
            WHERE date(ReleasedDate) IS NOT NULL
            GROUP BY strftime('%Y-%m', ReleasedDate)
        ),
        completion AS (
            SELECT
                strftime('%Y-%m', CompletedDate)
                    AS Period,
                COUNT(*) AS RecordedCompletedOrders,
                SUM(ScheduleEligible)
                    AS ScheduleEligibleOrders,
                SUM(OnTimeCompletion)
                    AS OnTimeCompletedOrders,
                SUM(ProductionCycleDays)
                    AS ProductionCycleDaysTotal,
                COUNT(ProductionCycleDays)
                    AS ProductionCycleEligibleOrders
            FROM vw_mfg_schedule_performance
            WHERE date(CompletedDate) IS NOT NULL
            GROUP BY strftime('%Y-%m', CompletedDate)
        ),
        costs AS (
            SELECT
                strftime('%Y-%m', CompletionDate)
                    AS Period,
                COUNT(*) AS CompletionLines,
                SUM(MaterialCostMinor)
                    AS MaterialCostMinor,
                SUM(DirectLaborCostMinor)
                    AS DirectLaborCostMinor,
                SUM(VariableOverheadCostMinor)
                    AS VariableOverheadCostMinor,
                SUM(FixedOverheadCostMinor)
                    AS FixedOverheadCostMinor,
                SUM(TotalCostMinor)
                    AS TotalCostMinor
            FROM vw_mfg_completion_line
            WHERE date(CompletionDate) IS NOT NULL
            GROUP BY strftime('%Y-%m', CompletionDate)
        ),
        periods AS (
            SELECT Period FROM releases
            UNION
            SELECT Period FROM completion
            UNION
            SELECT Period FROM costs
        )
        SELECT
            CAST(substr(p.Period, 1, 4) AS INTEGER)
                AS CalendarYear,

            CAST(substr(p.Period, 6, 2) AS INTEGER)
                AS CalendarMonth,

            p.Period,

            COALESCE(r.ReleasedWorkOrders, 0)
                AS ReleasedWorkOrders,

            COALESCE(c.RecordedCompletedOrders, 0)
                AS RecordedCompletedOrders,

            COALESCE(c.ScheduleEligibleOrders, 0)
                AS ScheduleEligibleOrders,

            COALESCE(c.OnTimeCompletedOrders, 0)
                AS OnTimeCompletedOrders,

            CASE
                WHEN c.ScheduleEligibleOrders > 0
                THEN 100.0 * c.OnTimeCompletedOrders
                    / c.ScheduleEligibleOrders
            END AS OnTimeCompletionPct,

            c.ProductionCycleDaysTotal,

            COALESCE(c.ProductionCycleEligibleOrders, 0)
                AS ProductionCycleEligibleOrders,

            CASE
                WHEN c.ProductionCycleEligibleOrders > 0
                THEN c.ProductionCycleDaysTotal
                    / c.ProductionCycleEligibleOrders
            END AS AverageProductionCycleDays,

            COALESCE(k.CompletionLines, 0)
                AS CompletionLines,

            k.MaterialCostMinor,
            k.DirectLaborCostMinor,
            k.VariableOverheadCostMinor,
            k.FixedOverheadCostMinor,
            k.TotalCostMinor

        FROM periods p

        LEFT JOIN releases r
            ON p.Period = r.Period

        LEFT JOIN completion c
            ON p.Period = c.Period

        LEFT JOIN costs k
            ON p.Period = k.Period;

-- VIEW: vw_mfg_operation
CREATE VIEW "vw_mfg_operation" AS
SELECT
            o.WorkOrderOperationID,
            o.WorkOrderID,
            w.ItemID,
            o.RoutingOperationID,
            o.OperationSequence,
            o.WorkCenterID,
            CAST(o.PlannedQuantity AS REAL)
                AS PlannedQuantity,
            CAST(o.PlannedLoadHours AS REAL)
                AS PlannedLoadHours,
            o.PlannedStartDate,
            o.PlannedEndDate,
            o.ActualStartDate,
            o.ActualEndDate,
            o.Status,

            CASE
                WHEN date(o.ActualEndDate) IS NOT NULL
                 AND date(o.PlannedEndDate) IS NOT NULL
                 AND date(o.ActualStartDate) IS NOT NULL
                 AND date(o.ActualEndDate)
                     >= date(o.ActualStartDate)
                THEN 1 ELSE 0
            END AS ScheduleEligible,

            CASE
                WHEN date(o.ActualEndDate) IS NOT NULL
                 AND date(o.PlannedEndDate) IS NOT NULL
                 AND date(o.ActualStartDate) IS NOT NULL
                 AND date(o.ActualEndDate)
                     >= date(o.ActualStartDate)
                THEN CASE
                    WHEN date(o.ActualEndDate)
                         <= date(o.PlannedEndDate)
                    THEN 1 ELSE 0
                END
            END AS OnTimeOperation

        FROM WorkOrderOperation o
        LEFT JOIN vw_mfg_work_order w
            ON o.WorkOrderID = w.WorkOrderID;

-- VIEW: vw_mfg_operation_schedule
CREATE VIEW "vw_mfg_operation_schedule" AS
SELECT
            s.WorkOrderOperationScheduleID,
            s.WorkOrderOperationID,
            o.WorkOrderID,
            s.WorkCenterID,
            o.WorkCenterID AS OperationWorkCenterID,
            s.ScheduleDate,
            CAST(s.ScheduledHours AS REAL)
                AS ScheduledHours,

            CASE
                WHEN s.WorkCenterID = o.WorkCenterID
                THEN 1 ELSE 0
            END AS WorkCenterConsistent

        FROM WorkOrderOperationSchedule s
        LEFT JOIN vw_mfg_operation o
            ON s.WorkOrderOperationID =
               o.WorkOrderOperationID;

-- VIEW: vw_mfg_production_attainment
CREATE VIEW "vw_mfg_production_attainment" AS
WITH completion AS (
            SELECT
                WorkOrderID,
                ItemID,
                COUNT(*) AS CompletionLineCount,
                SUM(
            CAST(
                ROUND(QuantityCompleted * 100, 0)
                AS INTEGER
            )
        )
                    AS CompletedQuantity
            FROM vw_mfg_completion_line
            GROUP BY WorkOrderID, ItemID
        )
        SELECT
            w.WorkOrderID,
            w.ItemID,
            w.Status,
            w.PlannedQuantity,
            COALESCE(c.CompletedQuantity, 0) / 100.0
            AS RecordedCompletedQuantity,
            COALESCE(c.CompletionLineCount, 0)
                AS CompletionLineCount,

            CASE
                WHEN w.PlannedQuantity IS NULL
                  OR w.PlannedQuantity <= 0
                    THEN 'INELIGIBLE'
                WHEN COALESCE(c.CompletionLineCount, 0) = 0
                    THEN 'NO_COMPLETION'
                WHEN c.CompletedQuantity >= CAST(
            ROUND(w.PlannedQuantity * 100, 0)
            AS INTEGER
        )
                    THEN 'FULL'
                ELSE 'PARTIAL'
            END AS QuantityStatus,

            CASE
                WHEN w.PlannedQuantity > 0
                THEN 100.0 *
                    COALESCE(c.CompletedQuantity, 0)
        / CAST(
            ROUND(w.PlannedQuantity * 100, 0)
            AS INTEGER
        )
            END AS ProductionAttainmentPct,

            CASE
                WHEN w.PlannedQuantity > 0
                 AND c.CompletedQuantity >= CAST(
            ROUND(w.PlannedQuantity * 100, 0)
            AS INTEGER
        )
                THEN 1 ELSE 0
            END AS MeetsPlannedQuantity

        FROM vw_mfg_work_order w
        LEFT JOIN completion c
            ON w.WorkOrderID = c.WorkOrderID
           AND w.ItemID = c.ItemID;

-- VIEW: vw_mfg_routing
CREATE VIEW "vw_mfg_routing" AS
SELECT
            RoutingID,
            ParentItemID,
            VersionNumber,
            EffectiveStartDate,
            EffectiveEndDate,
            Status
        FROM Routing;

-- VIEW: vw_mfg_routing_operation
CREATE VIEW "vw_mfg_routing_operation" AS
SELECT
            o.RoutingOperationID,
            o.RoutingID,
            r.ParentItemID,
            o.OperationSequence,
            o.OperationCode,
            o.OperationName,
            o.WorkCenterID,
            CAST(o.StandardSetupHours AS REAL)
                AS StandardSetupHours,
            CAST(o.StandardRunHoursPerUnit AS REAL)
                AS StandardRunHoursPerUnit,
            CAST(o.StandardQueueDays AS REAL)
                AS StandardQueueDays,
            r.Status AS RoutingStatus
        FROM RoutingOperation o
        LEFT JOIN vw_mfg_routing r
            ON o.RoutingID = r.RoutingID;

-- VIEW: vw_mfg_schedule_performance
CREATE VIEW "vw_mfg_schedule_performance" AS
WITH dates AS (
            SELECT
                WorkOrderID,
                ItemID,
                Status,
                ReleasedDate,
                DueDate,
                CompletedDate,

                julianday(date(CompletedDate))
                    - julianday(date(ReleasedDate))
                    AS RawProductionCycleDays,

                julianday(date(CompletedDate))
                    - julianday(date(DueDate))
                    AS RawCompletionDelayDays

            FROM vw_mfg_work_order
        )
        SELECT
            *,

            CASE
                WHEN RawProductionCycleDays >= 0
                THEN RawProductionCycleDays
            END AS ProductionCycleDays,

            CASE
                WHEN RawProductionCycleDays >= 0
                 AND RawCompletionDelayDays IS NOT NULL
                THEN 1 ELSE 0
            END AS ScheduleEligible,

            CASE
                WHEN RawProductionCycleDays >= 0
                 AND RawCompletionDelayDays IS NOT NULL
                THEN CASE
                    WHEN RawCompletionDelayDays <= 0
                    THEN 1 ELSE 0
                END
            END AS OnTimeCompletion,

            CASE
                WHEN RawProductionCycleDays < 0
                    THEN 'INVALID_CYCLE'
                WHEN RawProductionCycleDays IS NULL
                  OR RawCompletionDelayDays IS NULL
                    THEN 'INELIGIBLE'
                WHEN RawCompletionDelayDays <= 0
                    THEN 'ON_TIME'
                ELSE 'LATE'
            END AS ScheduleStatus

        FROM dates;

-- VIEW: vw_mfg_standard_cost
CREATE VIEW "vw_mfg_standard_cost" AS
WITH costs AS (
            SELECT
                WorkOrderID,
                ItemID,
                COUNT(*) AS CompletionLines,
                SUM(QuantityCompleted)
                    AS CompletedQuantity,
                SUM(MaterialCostMinor)
                    AS MaterialCostMinor,
                SUM(DirectLaborCostMinor)
                    AS DirectLaborCostMinor,
                SUM(VariableOverheadCostMinor)
                    AS VariableOverheadCostMinor,
                SUM(FixedOverheadCostMinor)
                    AS FixedOverheadCostMinor,
                SUM(ConversionCostMinor)
                    AS ConversionCostMinor,
                SUM(TotalCostMinor)
                    AS TotalCostMinor

            FROM vw_mfg_completion_line

            GROUP BY WorkOrderID, ItemID
        )
        SELECT
            w.WorkOrderID,
            w.ItemID,
            COALESCE(c.CompletionLines, 0)
                AS CompletionLines,
            c.CompletedQuantity,
            c.MaterialCostMinor,
            c.DirectLaborCostMinor,
            c.VariableOverheadCostMinor,
            c.FixedOverheadCostMinor,
            c.ConversionCostMinor,
            c.TotalCostMinor,

            CASE
                WHEN c.CompletedQuantity > 0
                THEN c.TotalCostMinor * 1.0
                    / c.CompletedQuantity
            END AS StandardCostPerUnitMinor,

            0 AS FinancialIntegrationApproved

        FROM vw_mfg_work_order w

        LEFT JOIN costs c
            ON w.WorkOrderID = c.WorkOrderID
           AND w.ItemID = c.ItemID;

-- VIEW: vw_mfg_work_center
CREATE VIEW "vw_mfg_work_center" AS
SELECT
            WorkCenterID,
            WorkCenterCode,
            WorkCenterName,
            Department,
            WarehouseID,
            ManagerEmployeeID,
            CAST(NominalDailyCapacityHours AS REAL)
                AS NominalDailyCapacityHours,
            IsActive
        FROM WorkCenter;

-- VIEW: vw_mfg_work_center_performance
CREATE VIEW "vw_mfg_work_center_performance" AS
WITH capacity AS (
            SELECT
                WorkCenterID,
                COUNT(*) AS CalendarScheduleDays,
                SUM(CapacityEligible)
                    AS EligibleDays,

                SUM(
                    CASE WHEN CapacityEligible = 1
                    THEN AvailableHours END
                ) AS AvailableHours,

                SUM(
                    CASE WHEN CapacityEligible = 1
                    THEN ScheduledHours END
                ) AS ScheduledHours,

                SUM(Overloaded) AS OverloadedDays,
                SUM(OverloadHours) AS OverloadHours

            FROM vw_mfg_daily_capacity
            GROUP BY WorkCenterID
        ),
        operations AS (
            SELECT
                WorkCenterID,
                COUNT(*) AS ProductionOperations,
                SUM(ScheduleEligible)
                    AS ScheduleEligibleOperations,
                SUM(OnTimeOperation)
                    AS OnTimeOperations
            FROM vw_mfg_operation
            GROUP BY WorkCenterID
        )
        SELECT
            w.WorkCenterID,
            w.WorkCenterCode,
            w.WorkCenterName,
            c.CalendarScheduleDays,
            c.EligibleDays,
            c.AvailableHours,
            c.ScheduledHours,
            c.OverloadedDays,
            c.OverloadHours,

            CASE
                WHEN c.AvailableHours > 0
                THEN 100.0 * c.ScheduledHours
                    / c.AvailableHours
            END AS ScheduledLoadPct,

            CASE
                WHEN c.EligibleDays > 0
                THEN 100.0 * c.OverloadedDays
                    / c.EligibleDays
            END AS OverloadDayPct,

            o.ProductionOperations,
            o.ScheduleEligibleOperations,
            o.OnTimeOperations,

            CASE
                WHEN o.ScheduleEligibleOperations > 0
                THEN 100.0 * o.OnTimeOperations
                    / o.ScheduleEligibleOperations
            END AS OnTimeOperationPct,

            0 AS ActualUtilisationApproved

        FROM vw_mfg_work_center w

        LEFT JOIN capacity c
            ON w.WorkCenterID = c.WorkCenterID

        LEFT JOIN operations o
            ON w.WorkCenterID = o.WorkCenterID;

-- VIEW: vw_mfg_work_order
CREATE VIEW "vw_mfg_work_order" AS
SELECT
            WorkOrderID,
            WorkOrderNumber,
            ItemID,
            BOMID,
            RoutingID,
            WarehouseID,
            CAST(PlannedQuantity AS REAL)
                AS PlannedQuantity,
            ReleasedDate,
            DueDate,
            CompletedDate,
            ClosedDate,
            Status,
            CostCenterID,
            ReleasedByEmployeeID,
            ClosedByEmployeeID,
            SupplyPlanRecommendationID
        FROM WorkOrder;

-- VIEW: vw_mfg_work_order_close
CREATE VIEW "vw_mfg_work_order_close" AS
SELECT
            WorkOrderCloseID,
            WorkOrderID,
            CloseDate,

            CASE WHEN MaterialVarianceAmount IS NULL THEN NULL ELSE CAST(ROUND(CAST(MaterialVarianceAmount AS REAL) * 100.0, 0) AS INTEGER) END
                AS MaterialVarianceMinor,

            CASE WHEN DirectLaborVarianceAmount IS NULL THEN NULL ELSE CAST(ROUND(CAST(DirectLaborVarianceAmount AS REAL) * 100.0, 0) AS INTEGER) END
                AS DirectLaborVarianceMinor,

            CASE WHEN OverheadVarianceAmount IS NULL THEN NULL ELSE CAST(ROUND(CAST(OverheadVarianceAmount AS REAL) * 100.0, 0) AS INTEGER) END
                AS OverheadVarianceMinor,

            CASE WHEN ConversionVarianceAmount IS NULL THEN NULL ELSE CAST(ROUND(CAST(ConversionVarianceAmount AS REAL) * 100.0, 0) AS INTEGER) END
                AS ConversionVarianceMinor,

            CASE WHEN TotalVarianceAmount IS NULL THEN NULL ELSE CAST(ROUND(CAST(TotalVarianceAmount AS REAL) * 100.0, 0) AS INTEGER) END
                AS TotalVarianceMinor,

            Status,
            ClosedByEmployeeID

        FROM WorkOrderClose;

-- VIEW: vw_prc_delivery_performance
CREATE VIEW "vw_prc_delivery_performance" AS
WITH order_completion AS (
    SELECT
        PurchaseOrderID,
        COUNT(*) AS OrderLineCount,

        SUM(
            CASE
                WHEN CompletionDate IS NOT NULL
                THEN 1 ELSE 0
            END
        ) AS CompletedLineCount,

        MAX(CompletionDate) AS LastCompletionDate

    FROM vw_prc_order_fulfilment

    GROUP BY PurchaseOrderID
),
base AS (
    SELECT
        o.PurchaseOrderID,
        o.SupplierID,
        o.OrderDate,
        o.ExpectedDeliveryDate,
        o.RecordedStatus,

        COALESCE(c.OrderLineCount, 0)
            AS OrderLineCount,

        COALESCE(c.CompletedLineCount, 0)
            AS CompletedLineCount,

        CASE
            WHEN c.OrderLineCount > 0
             AND c.OrderLineCount =
                 c.CompletedLineCount
            THEN 1 ELSE 0
        END AS AllLinesCompleted,

        CASE
            WHEN c.OrderLineCount > 0
             AND c.OrderLineCount =
                 c.CompletedLineCount
            THEN c.LastCompletionDate
        END AS CompletionDate

    FROM vw_prc_order_header o

    LEFT JOIN order_completion c
        ON c.PurchaseOrderID = o.PurchaseOrderID
)
SELECT
    *,

    CASE
        WHEN AllLinesCompleted = 0 THEN NULL
        WHEN CompletionDate <= ExpectedDeliveryDate
            THEN 1
        ELSE 0
    END AS OnTimeDelivery,

    CASE
        WHEN CompletionDate IS NOT NULL
        THEN CAST(
            julianday(CompletionDate)
            - julianday(OrderDate)
            AS INTEGER
        )
    END AS DeliveryLeadDays,

    CASE
        WHEN CompletionDate IS NOT NULL
        THEN CAST(
            julianday(CompletionDate)
            - julianday(ExpectedDeliveryDate)
            AS INTEGER
        )
    END AS DeliveryVarianceDays,

    0 AS BusinessApproved

FROM base;

-- VIEW: vw_prc_disbursement_payment
CREATE VIEW "vw_prc_disbursement_payment" AS
SELECT
    p.DisbursementID,
    p.PaymentNumber,
    p.PaymentDate,
    p.SupplierID,
    p.PurchaseInvoiceID,
    p.Amount,

    CAST(ROUND(CAST(p.Amount AS REAL) * 100, 0) AS INTEGER) AS AmountMinor,

    p.PaymentMethod,
    p.ApprovedByEmployeeID,
    p.ClearedDate,

    i.InvoiceDate,
    i.DueDate,
    i.GrandTotalMinor AS InvoiceAmountMinor,

    CASE
        WHEN i.PurchaseInvoiceID IS NOT NULL
        THEN 1 ELSE 0
    END AS InvoiceFound,

    CASE
        WHEN p.SupplierID = i.SupplierID
        THEN 1 ELSE 0
    END AS SupplierMatch,

    CASE
        WHEN p.PaymentDate >= i.InvoiceDate
        THEN 1 ELSE 0
    END AS ChronologyMatch,

    CASE
        WHEN i.PurchaseInvoiceID IS NOT NULL
         AND p.SupplierID = i.SupplierID
         AND p.PaymentDate >= i.InvoiceDate
         AND p.PaymentDate <= '2027-02-23'
        THEN 1 ELSE 0
    END AS EligibleForDiagnosticAllocation,

    '2027-02-23' AS ReportingCutoff,

    CAST(strftime('%Y', p.PaymentDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', p.PaymentDate) AS INTEGER)
        AS CalendarMonth,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM DisbursementPayment p

LEFT JOIN vw_prc_invoice_header i
    ON i.PurchaseInvoiceID = p.PurchaseInvoiceID;

-- VIEW: vw_prc_invoice_balance
CREATE VIEW "vw_prc_invoice_balance" AS
WITH eligible_payments AS (
    SELECT
        PurchaseInvoiceID,
        DisbursementID,
        PaymentDate,
        AmountMinor,
        InvoiceAmountMinor,

        SUM(AmountMinor) OVER (
            PARTITION BY PurchaseInvoiceID
            ORDER BY PaymentDate, DisbursementID
            ROWS BETWEEN UNBOUNDED PRECEDING
                     AND CURRENT ROW
        ) AS CumulativePaymentMinor

    FROM vw_prc_disbursement_payment

    WHERE EligibleForDiagnosticAllocation = 1
),
allocated AS (
    SELECT
        PurchaseInvoiceID,

        COUNT(*) AS EligiblePaymentCount,

        SUM(AmountMinor)
            AS AllocatedPaymentMinor,

        MIN(
            CASE
                WHEN CumulativePaymentMinor >=
                     InvoiceAmountMinor
                THEN PaymentDate
            END
        ) AS SettlementDate

    FROM eligible_payments

    GROUP BY PurchaseInvoiceID
),
base AS (
    SELECT
        i.PurchaseInvoiceID,
        i.SupplierID,
        i.InvoiceDate,
        i.DueDate,
        i.RecordedStatus,

        i.GrandTotalMinor AS InvoiceAmountMinor,

        COALESCE(a.EligiblePaymentCount, 0)
            AS EligiblePaymentCount,

        COALESCE(a.AllocatedPaymentMinor, 0)
            AS AllocatedPaymentMinor,

        i.GrandTotalMinor -
            COALESCE(a.AllocatedPaymentMinor, 0)
            AS SignedBalanceMinor,

        a.SettlementDate,

        '2027-02-23' AS ReportingCutoff

    FROM vw_prc_invoice_header i

    LEFT JOIN allocated a
        ON a.PurchaseInvoiceID = i.PurchaseInvoiceID
),
balances AS (
    SELECT
        *,

        MAX(SignedBalanceMinor, 0)
            AS OutstandingBalanceMinor,

        MAX(-SignedBalanceMinor, 0)
            AS ExcessPaymentMinor,

        CASE
            WHEN SignedBalanceMinor > 0
            THEN MAX(
                CAST(
                    julianday(ReportingCutoff)
                    - julianday(DueDate)
                    AS INTEGER
                ),
                0
            )
            ELSE 0
        END AS OverdueDays

    FROM base
)
SELECT
    *,

    CASE
        WHEN OutstandingBalanceMinor = 0
            THEN 'Settled'

        WHEN DueDate IS NULL
            THEN 'Unknown due date'

        WHEN OverdueDays = 0
            THEN 'Not overdue'

        WHEN OverdueDays <= 30
            THEN '1-30'

        WHEN OverdueDays <= 60
            THEN '31-60'

        WHEN OverdueDays <= 90
            THEN '61-90'

        ELSE 'Over 90'

    END AS AgeingBucket,

    CASE
        WHEN SignedBalanceMinor < 0
            THEN 'Overpaid'

        WHEN SignedBalanceMinor = 0
            THEN 'Paid'

        WHEN AllocatedPaymentMinor > 0
            THEN 'Partially Paid'

        ELSE 'Unpaid'

    END AS CalculatedStatus,

    CASE
        WHEN SettlementDate IS NULL THEN NULL
        WHEN SettlementDate <= DueDate THEN 1
        ELSE 0
    END AS OnTimeSettlement,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM balances;

-- VIEW: vw_prc_invoice_header
CREATE VIEW "vw_prc_invoice_header" AS
SELECT
    i.PurchaseInvoiceID,
    i.InvoiceNumber,
    i.InvoiceDate,
    i.ReceivedDate,
    i.DueDate,
    i.PurchaseOrderID,
    i.SupplierID,
    i.SubTotal,
    i.TaxAmount,
    i.GrandTotal,

    CAST(ROUND(CAST(i.SubTotal AS REAL) * 100, 0) AS INTEGER) AS SubTotalMinor,
    CAST(ROUND(CAST(i.TaxAmount AS REAL) * 100, 0) AS INTEGER) AS TaxAmountMinor,
    CAST(ROUND(CAST(i.GrandTotal AS REAL) * 100, 0) AS INTEGER) AS GrandTotalMinor,

    i.Status AS RecordedStatus,
    i.ApprovedByEmployeeID,
    i.ApprovedDate,

    s.DefaultCurrency,

    CAST(strftime('%Y', i.InvoiceDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', i.InvoiceDate) AS INTEGER)
        AS CalendarMonth,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseInvoice i

LEFT JOIN vw_prc_supplier s
    ON s.SupplierID = i.SupplierID;

-- VIEW: vw_prc_invoice_line
CREATE VIEW "vw_prc_invoice_line" AS
SELECT
    l.PILineID,
    l.PurchaseInvoiceID,
    l.POLineID,
    l.GoodsReceiptLineID,
    l.AccrualJournalEntryID,
    l.LineNumber,
    l.ItemID,
    l.Quantity,
    l.UnitCost,
    l.LineTotal,

    CAST(ROUND(CAST(l.UnitCost AS REAL) * 100, 0) AS INTEGER) AS UnitCostMinor,
    CAST(ROUND(CAST(l.LineTotal AS REAL) * 100, 0) AS INTEGER) AS LineTotalMinor,

    i.SupplierID,
    i.PurchaseOrderID,
    i.InvoiceDate,
    i.DueDate,
    i.RecordedStatus,
    i.CalendarYear,
    i.CalendarMonth,
    i.DefaultCurrency,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseInvoiceLine l

LEFT JOIN vw_prc_invoice_header i
    ON i.PurchaseInvoiceID = l.PurchaseInvoiceID;

-- VIEW: vw_prc_monthly_invoice_performance
CREATE VIEW "vw_prc_monthly_invoice_performance" AS
SELECT
    CalendarYear,
    CalendarMonth,

    COUNT(*) AS InvoiceCount,

    SUM(SubTotalMinor) AS SubTotalMinor,
    SUM(TaxAmountMinor) AS TaxAmountMinor,
    SUM(GrandTotalMinor) AS GrandTotalMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_invoice_header

GROUP BY
    CalendarYear,
    CalendarMonth;

-- VIEW: vw_prc_monthly_order_performance
CREATE VIEW "vw_prc_monthly_order_performance" AS
SELECT
    CalendarYear,
    CalendarMonth,

    COUNT(*) AS PurchaseOrderCount,

    COUNT(DISTINCT SupplierID)
        AS ActiveSupplierCount,

    SUM(OrderTotalMinor)
        AS RecordedCommitmentsMinor,

    AVG(OrderTotalMinor)
        AS AverageOrderValueMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_order_header

GROUP BY
    CalendarYear,
    CalendarMonth;

-- VIEW: vw_prc_monthly_payment_performance
CREATE VIEW "vw_prc_monthly_payment_performance" AS
SELECT
    CalendarYear,
    CalendarMonth,

    COUNT(*) AS PaymentCount,

    SUM(AmountMinor)
        AS RecordedPaymentValueMinor,

    SUM(
        CASE
            WHEN EligibleForDiagnosticAllocation = 1
            THEN AmountMinor
            ELSE 0
        END
    ) AS EligiblePaymentValueMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_disbursement_payment

GROUP BY
    CalendarYear,
    CalendarMonth;

-- VIEW: vw_prc_order_fulfilment
CREATE VIEW "vw_prc_order_fulfilment" AS
WITH receipt_checks AS (
    SELECT
        r.POLineID,
        r.GoodsReceiptLineID,
        r.ReceiptDate,
        r.QuantityReceived,

        CASE
            WHEN r.ItemID = o.ItemID
            THEN 1 ELSE 0
        END AS ItemMatch,

        CASE
            WHEN r.PurchaseOrderID = o.PurchaseOrderID
            THEN 1 ELSE 0
        END AS OrderMatch,

        CASE
            WHEN r.ReceiptDate >= o.OrderDate
            THEN 1 ELSE 0
        END AS DateMatch

    FROM vw_prc_receipt_line r

    JOIN vw_prc_order_line o
        ON o.POLineID = r.POLineID
),
receipt_profile AS (
    SELECT
        POLineID,
        COUNT(*) AS ReceiptLineCount,

        SUM(
            CASE WHEN ItemMatch = 0
            THEN 1 ELSE 0 END
        ) AS ItemConflicts,

        SUM(
            CASE WHEN OrderMatch = 0
            THEN 1 ELSE 0 END
        ) AS OrderConflicts,

        SUM(
            CASE WHEN DateMatch = 0
            THEN 1 ELSE 0 END
        ) AS DateConflicts

    FROM receipt_checks
    GROUP BY POLineID
),
eligible AS (
    SELECT
        POLineID,
        GoodsReceiptLineID,
        ReceiptDate,

        CAST(
            ROUND(
                CAST(QuantityReceived AS REAL) * 100,
                0
            ) AS INTEGER
        ) AS QuantityScaled

    FROM receipt_checks

    WHERE ItemMatch = 1
      AND OrderMatch = 1
      AND DateMatch = 1
),
running_receipts AS (
    SELECT
        *,

        SUM(QuantityScaled) OVER (
            PARTITION BY POLineID
            ORDER BY ReceiptDate, GoodsReceiptLineID
            ROWS BETWEEN UNBOUNDED PRECEDING
                     AND CURRENT ROW
        ) AS CumulativeQuantityScaled

    FROM eligible
),
aggregated AS (
    SELECT
        r.POLineID,

        COUNT(*) AS EligibleReceiptLines,

        SUM(r.QuantityScaled)
            AS ReceivedQuantityScaled,

        MIN(
            CASE
                WHEN r.CumulativeQuantityScaled >=
                    CAST(
                        ROUND(
                            CAST(o.Quantity AS REAL) * 100,
                            0
                        ) AS INTEGER
                    )
                THEN r.ReceiptDate
            END
        ) AS CompletionDate

    FROM running_receipts r

    JOIN vw_prc_order_line o
        ON o.POLineID = r.POLineID

    GROUP BY r.POLineID
),
base AS (
    SELECT
        o.POLineID,
        o.PurchaseOrderID,
        o.SupplierID,
        o.ItemID,
        o.OrderDate,
        o.ExpectedDeliveryDate,
        o.Quantity AS OrderedQuantity,

        CAST(
            ROUND(
                CAST(o.Quantity AS REAL) * 100,
                0
            ) AS INTEGER
        ) AS OrderedQuantityScaled,

        COALESCE(a.ReceivedQuantityScaled, 0)
            AS ReceivedQuantityScaled,

        COALESCE(a.EligibleReceiptLines, 0)
            AS EligibleReceiptLines,

        COALESCE(p.ReceiptLineCount, 0)
            AS ReceiptLineCount,

        COALESCE(p.ItemConflicts, 0)
            AS ItemConflicts,

        COALESCE(p.OrderConflicts, 0)
            AS OrderConflicts,

        COALESCE(p.DateConflicts, 0)
            AS DateConflicts,

        a.CompletionDate

    FROM vw_prc_order_line o

    LEFT JOIN aggregated a
        ON a.POLineID = o.POLineID

    LEFT JOIN receipt_profile p
        ON p.POLineID = o.POLineID
)
SELECT
    *,

    ReceivedQuantityScaled / 100.0
        AS EligibleReceivedQuantity,

    CASE
        WHEN EligibleReceiptLines = 0
            THEN 'No observed eligible receipt'

        WHEN ReceivedQuantityScaled <
             OrderedQuantityScaled
            THEN 'Partially received'

        WHEN ReceivedQuantityScaled =
             OrderedQuantityScaled
            THEN 'Fully received'

        ELSE 'Overreceived'

    END AS FulfilmentClassification,

    CASE
        WHEN CompletionDate IS NULL THEN NULL
        WHEN CompletionDate <= ExpectedDeliveryDate
            THEN 1
        ELSE 0
    END AS OnTimeCompletion,

    0 AS BusinessApproved

FROM base;

-- VIEW: vw_prc_order_header
CREATE VIEW "vw_prc_order_header" AS
SELECT
    o.PurchaseOrderID,
    o.PONumber,
    o.OrderDate,
    o.SupplierID,
    o.RequisitionID,
    o.ExpectedDeliveryDate,
    o.Status AS RecordedStatus,
    o.CreatedByEmployeeID,
    o.ApprovedByEmployeeID,
    o.OrderTotal,

    CAST(ROUND(CAST(o.OrderTotal AS REAL) * 100, 0) AS INTEGER)
        AS OrderTotalMinor,

    s.SupplierCategory,
    s.SupplierRiskRating,
    s.DefaultCurrency,

    CAST(strftime('%Y', o.OrderDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', o.OrderDate) AS INTEGER)
        AS CalendarMonth,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseOrder o

LEFT JOIN vw_prc_supplier s
    ON s.SupplierID = o.SupplierID;

-- VIEW: vw_prc_order_line
CREATE VIEW "vw_prc_order_line" AS
SELECT
    l.POLineID,
    l.PurchaseOrderID,
    l.RequisitionID,
    l.LineNumber,
    l.ItemID,
    l.Quantity,
    l.UnitCost,
    l.LineTotal,

    CAST(ROUND(CAST(l.UnitCost AS REAL) * 100, 0) AS INTEGER) AS UnitCostMinor,
    CAST(ROUND(CAST(l.LineTotal AS REAL) * 100, 0) AS INTEGER) AS LineTotalMinor,

    o.SupplierID,
    o.OrderDate,
    o.ExpectedDeliveryDate,
    o.RecordedStatus,
    o.CalendarYear,
    o.CalendarMonth,
    o.DefaultCurrency,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseOrderLine l

LEFT JOIN vw_prc_order_header o
    ON o.PurchaseOrderID = l.PurchaseOrderID;

-- VIEW: vw_prc_payables_ageing
CREATE VIEW "vw_prc_payables_ageing" AS
SELECT
    ReportingCutoff,
    AgeingBucket,
    COUNT(*) AS InvoiceCount,

    SUM(InvoiceAmountMinor)
        AS InvoiceAmountMinor,

    SUM(AllocatedPaymentMinor)
        AS AllocatedPaymentMinor,

    SUM(OutstandingBalanceMinor)
        AS OutstandingBalanceMinor,

    SUM(ExcessPaymentMinor)
        AS ExcessPaymentMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_invoice_balance

GROUP BY
    ReportingCutoff,
    AgeingBucket;

-- VIEW: vw_prc_purchase_price_variance
CREATE VIEW "vw_prc_purchase_price_variance" AS
WITH base AS (
    SELECT
        m.PILineID,
        m.PurchaseInvoiceID,
        m.POLineID,
        m.SupplierID,
        m.ItemID,
        m.InvoiceDate,
        m.InvoiceQuantity,
        m.InvoiceUnitCostMinor,
        o.UnitCostMinor AS OrderUnitCostMinor,
        m.ComparablePrice,
        m.StructuralMatch,

        CAST(
            ROUND(
                CAST(m.InvoiceQuantity AS REAL) * 100,
                0
            ) AS INTEGER
        ) AS QuantityScaled

    FROM vw_prc_three_way_matching m

    LEFT JOIN vw_prc_order_line o
        ON o.POLineID = m.POLineID
),
calculated AS (
    SELECT
        *,

        CASE
            WHEN ComparablePrice = 1
            THEN
                (
                    InvoiceUnitCostMinor
                    - OrderUnitCostMinor
                ) * QuantityScaled
        END AS VarianceNumerator

    FROM base
)
SELECT
    *,

    CASE
        WHEN ComparablePrice = 0 THEN NULL

        WHEN VarianceNumerator >= 0
        THEN CAST(
            (VarianceNumerator + 50) / 100
            AS INTEGER
        )

        ELSE -CAST(
            (-VarianceNumerator + 50) / 100
            AS INTEGER
        )

    END AS PurchasePriceVarianceMinor,

    0 AS BusinessApproved

FROM calculated;

-- VIEW: vw_prc_receipt_header
CREATE VIEW "vw_prc_receipt_header" AS
SELECT
    r.GoodsReceiptID,
    r.ReceiptNumber,
    r.ReceiptDate,
    r.PurchaseOrderID,
    r.WarehouseID,
    r.ReceivedByEmployeeID,
    r.Status AS RecordedStatus,

    o.SupplierID,
    o.OrderDate,
    o.ExpectedDeliveryDate,

    CASE
        WHEN r.ReceiptDate >= o.OrderDate
        THEN 1 ELSE 0
    END AS ChronologyMatch,

    CAST(strftime('%Y', r.ReceiptDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', r.ReceiptDate) AS INTEGER)
        AS CalendarMonth,

    0 AS BusinessApproved

FROM GoodsReceipt r

LEFT JOIN vw_prc_order_header o
    ON o.PurchaseOrderID = r.PurchaseOrderID;

-- VIEW: vw_prc_receipt_line
CREATE VIEW "vw_prc_receipt_line" AS
SELECT
    l.GoodsReceiptLineID,
    l.GoodsReceiptID,
    l.POLineID,
    l.LineNumber,
    l.ItemID,
    l.QuantityReceived,
    l.ExtendedStandardCost,

    CAST(ROUND(CAST(l.ExtendedStandardCost AS REAL) * 100, 0) AS INTEGER)
        AS ExtendedStandardCostMinor,

    h.ReceiptDate,
    h.PurchaseOrderID,
    h.WarehouseID,
    h.SupplierID,
    h.OrderDate,
    h.ExpectedDeliveryDate,
    h.RecordedStatus,
    h.ChronologyMatch,
    h.CalendarYear,
    h.CalendarMonth,

    0 AS BusinessApproved

FROM GoodsReceiptLine l

LEFT JOIN vw_prc_receipt_header h
    ON h.GoodsReceiptID = l.GoodsReceiptID;

-- VIEW: vw_prc_requisition
CREATE VIEW "vw_prc_requisition" AS
SELECT
    RequisitionID,
    RequisitionNumber,
    RequestDate,
    RequestedByEmployeeID,
    CostCenterID,
    ItemID,
    Quantity,
    EstimatedUnitCost,

    CAST(ROUND(CAST(EstimatedUnitCost AS REAL) * 100, 0) AS INTEGER)
        AS EstimatedUnitCostMinor,

    ApprovedByEmployeeID,
    ApprovedDate,
    Status AS RecordedStatus,
    SupplyPlanRecommendationID,

    CASE
        WHEN ApprovedDate >= RequestDate
        THEN CAST(
            julianday(ApprovedDate)
            - julianday(RequestDate)
            AS INTEGER
        )
    END AS ApprovalDays,

    0 AS BusinessApproved
FROM PurchaseRequisition;

-- VIEW: vw_prc_requisition_conversion
CREATE VIEW "vw_prc_requisition_conversion" AS
WITH linked_orders AS (
    SELECT
        l.RequisitionID,
        COUNT(*) AS LinkedOrderLines,
        COUNT(DISTINCT l.PurchaseOrderID)
            AS LinkedOrders,
        MIN(o.OrderDate) AS FirstOrderDate
    FROM PurchaseOrderLine l
    JOIN PurchaseOrder o
        ON o.PurchaseOrderID = l.PurchaseOrderID
    GROUP BY l.RequisitionID
)
SELECT
    r.*,

    COALESCE(l.LinkedOrderLines, 0)
        AS LinkedOrderLines,

    COALESCE(l.LinkedOrders, 0)
        AS LinkedOrders,

    l.FirstOrderDate,

    CASE
        WHEN l.FirstOrderDate >= r.RequestDate
        THEN CAST(
            julianday(l.FirstOrderDate)
            - julianday(r.RequestDate)
            AS INTEGER
        )
    END AS ConversionDays,

    CASE
        WHEN l.FirstOrderDate < r.RequestDate
        THEN 1 ELSE 0
    END AS NegativeConversionCycle,

    CASE
        WHEN COALESCE(l.LinkedOrders, 0) > 0
        THEN 1 ELSE 0
    END AS ConvertedFlag

FROM vw_prc_requisition r

LEFT JOIN linked_orders l
    ON l.RequisitionID = r.RequisitionID;

-- VIEW: vw_prc_supplier
CREATE VIEW "vw_prc_supplier" AS
SELECT
    SupplierID,
    SupplierName,
    City,
    State,
    Country,
    PaymentTerms,
    IsApproved,
    SupplierCategory,
    SupplierRiskRating,
    DefaultCurrency,
    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved
FROM Supplier;

-- VIEW: vw_prc_supplier_performance
CREATE VIEW "vw_prc_supplier_performance" AS
WITH orders AS (
    SELECT
        SupplierID,
        COUNT(*) AS PurchaseOrderCount,
        SUM(OrderTotalMinor)
            AS RecordedCommitmentsMinor

    FROM vw_prc_order_header

    GROUP BY SupplierID
),
delivery AS (
    SELECT
        SupplierID,

        SUM(AllLinesCompleted)
            AS CompletedOrders,

        SUM(
            CASE WHEN OnTimeDelivery = 1
            THEN 1 ELSE 0 END
        ) AS OnTimeCompletedOrders

    FROM vw_prc_delivery_performance

    GROUP BY SupplierID
),
invoices AS (
    SELECT
        SupplierID,
        COUNT(*) AS InvoiceCount,

        SUM(GrandTotalMinor)
            AS RecordedInvoiceValueMinor

    FROM vw_prc_invoice_header

    GROUP BY SupplierID
),
balances AS (
    SELECT
        SupplierID,

        SUM(OutstandingBalanceMinor)
            AS OutstandingBalanceMinor,

        SUM(ExcessPaymentMinor)
            AS ExcessPaymentMinor,

        SUM(
            CASE WHEN SettlementDate IS NOT NULL
            THEN 1 ELSE 0 END
        ) AS SettledInvoices,

        SUM(
            CASE WHEN OnTimeSettlement = 1
            THEN 1 ELSE 0 END
        ) AS OnTimeSettledInvoices

    FROM vw_prc_invoice_balance

    GROUP BY SupplierID
),
payments AS (
    SELECT
        SupplierID,
        COUNT(*) AS PaymentCount,

        SUM(AmountMinor)
            AS RecordedPaymentValueMinor

    FROM vw_prc_disbursement_payment

    GROUP BY SupplierID
)
SELECT
    s.SupplierID,
    s.SupplierName,
    s.SupplierCategory,
    s.SupplierRiskRating,
    s.IsApproved,
    s.DefaultCurrency,
    s.PaymentTerms,

    COALESCE(o.PurchaseOrderCount, 0)
        AS PurchaseOrderCount,

    COALESCE(o.RecordedCommitmentsMinor, 0)
        AS RecordedCommitmentsMinor,

    100.0 *
        COALESCE(o.RecordedCommitmentsMinor, 0)
        / NULLIF(
            (
                SELECT SUM(RecordedCommitmentsMinor)
                FROM orders
            ),
            0
        ) AS CommitmentSharePct,

    COALESCE(d.CompletedOrders, 0)
        AS CompletedOrders,

    COALESCE(d.OnTimeCompletedOrders, 0)
        AS OnTimeCompletedOrders,

    100.0 *
        d.OnTimeCompletedOrders
        / NULLIF(d.CompletedOrders, 0)
        AS DiagnosticOnTimeDeliveryPct,

    COALESCE(i.InvoiceCount, 0)
        AS InvoiceCount,

    COALESCE(i.RecordedInvoiceValueMinor, 0)
        AS RecordedInvoiceValueMinor,

    COALESCE(p.PaymentCount, 0)
        AS PaymentCount,

    COALESCE(p.RecordedPaymentValueMinor, 0)
        AS RecordedPaymentValueMinor,

    COALESCE(b.OutstandingBalanceMinor, 0)
        AS OutstandingBalanceMinor,

    COALESCE(b.ExcessPaymentMinor, 0)
        AS ExcessPaymentMinor,

    COALESCE(b.SettledInvoices, 0)
        AS SettledInvoices,

    COALESCE(b.OnTimeSettledInvoices, 0)
        AS OnTimeSettledInvoices,

    100.0 *
        b.OnTimeSettledInvoices
        / NULLIF(b.SettledInvoices, 0)
        AS DiagnosticOnTimeSettlementPct,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_supplier s

LEFT JOIN orders o
    ON o.SupplierID = s.SupplierID

LEFT JOIN delivery d
    ON d.SupplierID = s.SupplierID

LEFT JOIN invoices i
    ON i.SupplierID = s.SupplierID

LEFT JOIN balances b
    ON b.SupplierID = s.SupplierID

LEFT JOIN payments p
    ON p.SupplierID = s.SupplierID;

-- VIEW: vw_prc_three_way_matching
CREATE VIEW "vw_prc_three_way_matching" AS
WITH invoice_quantity AS (
    SELECT
        GoodsReceiptLineID,

        SUM(
            CAST(
                ROUND(
                    CAST(Quantity AS REAL) * 100,
                    0
                ) AS INTEGER
            )
        ) AS InvoicedQuantityScaled

    FROM vw_prc_invoice_line

    WHERE GoodsReceiptLineID IS NOT NULL

    GROUP BY GoodsReceiptLineID
),
checks AS (
    SELECT
        i.PILineID,
        i.PurchaseInvoiceID,
        i.POLineID,
        i.GoodsReceiptLineID,
        i.ItemID,
        i.SupplierID,
        i.InvoiceDate,
        i.Quantity AS InvoiceQuantity,
        i.UnitCostMinor AS InvoiceUnitCostMinor,

        o.UnitCostMinor AS OrderUnitCostMinor,
        o.OrderDate,
        r.ReceiptDate,
        r.QuantityReceived,

        CASE
            WHEN o.POLineID IS NOT NULL
            THEN 1 ELSE 0
        END AS PurchaseOrderLineFound,

        CASE
            WHEN r.GoodsReceiptLineID IS NOT NULL
            THEN 1 ELSE 0
        END AS GoodsReceiptLineFound,

        CASE
            WHEN i.ItemID = o.ItemID
            THEN 1 ELSE 0
        END AS PurchaseOrderItemMatch,

        CASE
            WHEN i.ItemID = r.ItemID
            THEN 1 ELSE 0
        END AS ReceiptItemMatch,

        CASE
            WHEN i.SupplierID = o.SupplierID
            THEN 1 ELSE 0
        END AS SupplierMatch,

        CASE
            WHEN i.PurchaseOrderID = o.PurchaseOrderID
            THEN 1 ELSE 0
        END AS InvoiceOrderMatch,

        CASE
            WHEN r.POLineID = i.POLineID
            THEN 1 ELSE 0
        END AS ReceiptOrderLineMatch,

        CASE
            WHEN r.PurchaseOrderID = o.PurchaseOrderID
            THEN 1 ELSE 0
        END AS ReceiptOrderHeaderMatch,

        CASE
            WHEN o.OrderDate <= r.ReceiptDate
             AND r.ReceiptDate <= i.InvoiceDate
            THEN 1 ELSE 0
        END AS ChronologyMatch,

        q.InvoicedQuantityScaled / 100.0
            AS TotalQuantityInvoicedAgainstReceipt,

        CASE
            WHEN r.GoodsReceiptLineID IS NULL
            THEN NULL

            WHEN q.InvoicedQuantityScaled >
                CAST(
                    ROUND(
                        CAST(r.QuantityReceived AS REAL)
                        * 100,
                        0
                    ) AS INTEGER
                )
            THEN 1 ELSE 0

        END AS ReceiptQuantityExceeded

    FROM vw_prc_invoice_line i

    LEFT JOIN vw_prc_order_line o
        ON o.POLineID = i.POLineID

    LEFT JOIN vw_prc_receipt_line r
        ON r.GoodsReceiptLineID = i.GoodsReceiptLineID

    LEFT JOIN invoice_quantity q
        ON q.GoodsReceiptLineID = i.GoodsReceiptLineID
),
classified AS (
    SELECT
        *,

        CASE
            WHEN PurchaseOrderLineFound = 1
             AND GoodsReceiptLineFound = 1
             AND PurchaseOrderItemMatch = 1
             AND ReceiptItemMatch = 1
             AND SupplierMatch = 1
             AND InvoiceOrderMatch = 1
             AND ReceiptOrderLineMatch = 1
             AND ReceiptOrderHeaderMatch = 1
            THEN 1 ELSE 0
        END AS StructuralMatch,

        CASE
            WHEN PurchaseOrderLineFound = 1
             AND PurchaseOrderItemMatch = 1
             AND SupplierMatch = 1
             AND InvoiceOrderMatch = 1
            THEN 1 ELSE 0
        END AS ComparablePrice

    FROM checks
)
SELECT
    *,

    CASE
        WHEN POLineID IS NULL
         AND GoodsReceiptLineID IS NULL
        THEN 'Non-PO invoice line'

        WHEN StructuralMatch = 1
        THEN 'Structural match'

        ELSE 'Structural exception'

    END AS Classification,

    CASE
        WHEN ComparablePrice = 1
        THEN InvoiceUnitCostMinor - OrderUnitCostMinor
    END AS UnitPriceVarianceMinor,

    0 AS BusinessApproved

FROM classified;

-- VIEW: vw_sales_commission_accrual
CREATE VIEW "vw_sales_commission_accrual" AS
SELECT
            a.*,
        CAST(ROUND(CAST(a."CommissionBaseAmount" AS REAL) * 100, 0) AS INTEGER) AS "CommissionBaseAmountMinor",
        CAST(ROUND(CAST(a."CommissionAmount" AS REAL) * 100, 0) AS INTEGER) AS "CommissionAmountMinor",
            CAST(strftime('%Y', a.AccrualDate) AS INTEGER)
                AS CalendarYear,
            CAST(strftime('%m', a.AccrualDate) AS INTEGER)
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesCommissionAccrual AS a;

-- VIEW: vw_sales_commission_adjustment
CREATE VIEW "vw_sales_commission_adjustment" AS
SELECT
            a.*,
        CAST(ROUND(CAST(a."CommissionBaseReductionAmount" AS REAL) * 100, 0) AS INTEGER) AS "CommissionBaseReductionAmountMinor",
        CAST(ROUND(CAST(a."CommissionAdjustmentAmount" AS REAL) * 100, 0) AS INTEGER) AS "CommissionAdjustmentAmountMinor",
            CAST(strftime('%Y', a.AdjustmentDate) AS INTEGER)
                AS CalendarYear,
            CAST(strftime('%m', a.AdjustmentDate) AS INTEGER)
                AS CalendarMonth,
            'Recorded source sign retained'
                AS AdjustmentSignPolicy,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesCommissionAdjustment AS a;

-- VIEW: vw_sales_commission_payment
CREATE VIEW "vw_sales_commission_payment" AS
SELECT
            p.*,
        CAST(ROUND(CAST(p."GrossAccrualAmount" AS REAL) * 100, 0) AS INTEGER) AS "GrossAccrualAmountMinor",
        CAST(ROUND(CAST(p."AdjustmentAmount" AS REAL) * 100, 0) AS INTEGER) AS "AdjustmentAmountMinor",
        CAST(ROUND(CAST(p."NetPaymentAmount" AS REAL) * 100, 0) AS INTEGER) AS "NetPaymentAmountMinor",
            CAST(strftime('%Y', p.PaymentDate) AS INTEGER)
                AS CalendarYear,
            CAST(strftime('%m', p.PaymentDate) AS INTEGER)
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesCommissionPayment AS p;

-- VIEW: vw_sales_credit_memo
CREATE VIEW "vw_sales_credit_memo" AS
SELECT
            c.*,
        CAST(ROUND(CAST(c."SubTotal" AS REAL) * 100, 0) AS INTEGER) AS "SubTotalMinor",
        CAST(ROUND(CAST(c."FreightCreditAmount" AS REAL) * 100, 0) AS INTEGER) AS "FreightCreditAmountMinor",
        CAST(ROUND(CAST(c."TaxAmount" AS REAL) * 100, 0) AS INTEGER) AS "TaxAmountMinor",
        CAST(ROUND(CAST(c."GrandTotal" AS REAL) * 100, 0) AS INTEGER) AS "GrandTotalMinor",
            CAST(strftime('%Y', c.CreditMemoDate) AS INTEGER)
                AS CalendarYear,
            CAST(strftime('%m', c.CreditMemoDate) AS INTEGER)
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM CreditMemo AS c;

-- VIEW: vw_sales_customer
CREATE VIEW "vw_sales_customer" AS
SELECT
            c.CustomerID,
            c.CustomerName,
            c.CustomerSegment,
            c.Industry,
            c.Region,
            c.City,
            c.State,
            c.Country,
            c.CustomerSince,
            c.SalesRepEmployeeID,
            c.PaymentTerms,
            c.IsActive,
            c.CreditLimit,
            CAST(ROUND(CAST(c.CreditLimit AS REAL) * 100, 0) AS INTEGER) AS CreditLimitMinor
        FROM Customer AS c;

-- VIEW: vw_sales_customer_monthly_activity
CREATE VIEW "vw_sales_customer_monthly_activity" AS
SELECT
            CustomerID,
            CalendarYear,
            CalendarMonth,

            COUNT(*) AS OrderCount,

            SUM(OrderTotalMinor)
                AS RecordedOrderValueMinor,

            MIN(OrderDate)
                AS FirstObservedOrderDate,

            MAX(OrderDate)
                AS LastObservedOrderDate,

            CASE
                WHEN COUNT(*) >= 2 THEN 1
                ELSE 0
            END AS MultipleOrdersInMonth,

            'All recorded order statuses'
                AS TransactionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM vw_sales_order_header

        GROUP BY
            CustomerID,
            CalendarYear,
            CalendarMonth;

-- VIEW: vw_sales_customer_refund
CREATE VIEW "vw_sales_customer_refund" AS
SELECT
            r.*,
        CAST(ROUND(CAST(r."Amount" AS REAL) * 100, 0) AS INTEGER) AS "AmountMinor",
            CAST(strftime('%Y', r.RefundDate) AS INTEGER)
                AS CalendarYear,
            CAST(strftime('%m', r.RefundDate) AS INTEGER)
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM CustomerRefund AS r;

-- VIEW: vw_sales_invoice_header
CREATE VIEW "vw_sales_invoice_header" AS
SELECT
            i.*,
        CAST(ROUND(CAST(i."SubTotal" AS REAL) * 100, 0) AS INTEGER) AS "SubTotalMinor",
        CAST(ROUND(CAST(i."FreightAmount" AS REAL) * 100, 0) AS INTEGER) AS "FreightAmountMinor",
        CAST(ROUND(CAST(i."TaxAmount" AS REAL) * 100, 0) AS INTEGER) AS "TaxAmountMinor",
        CAST(ROUND(CAST(i."GrandTotal" AS REAL) * 100, 0) AS INTEGER) AS "GrandTotalMinor",
            c.CustomerName,
            c.CustomerSegment,
            c.Region,
            CAST(strftime('%Y', i.InvoiceDate) AS INTEGER) AS CalendarYear,
            CAST(strftime('%m', i.InvoiceDate) AS INTEGER) AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesInvoice AS i

        LEFT JOIN vw_sales_customer AS c
          ON i.CustomerID = c.CustomerID;

-- VIEW: vw_sales_invoice_line
CREATE VIEW "vw_sales_invoice_line" AS
SELECT
            l.*,
        CAST(ROUND(CAST(l."BaseListPrice" AS REAL) * 100, 0) AS INTEGER) AS "BaseListPriceMinor",
        CAST(ROUND(CAST(l."UnitPrice" AS REAL) * 100, 0) AS INTEGER) AS "UnitPriceMinor",
        CAST(ROUND(CAST(l."LineTotal" AS REAL) * 100, 0) AS INTEGER) AS "LineTotalMinor",
            i.InvoiceDate,
            i.CustomerID,
            i.SalesOrderID,
            i.CustomerSegment,
            i.Region,
            i.Status AS InvoiceStatus,
            i.CalendarYear,
            i.CalendarMonth,
            CASE
                WHEN p.ItemID IS NULL THEN 0
                ELSE 1
            END AS ItemMatched,
            'Provisional' AS ReportingStatus
        FROM SalesInvoiceLine AS l

        LEFT JOIN vw_sales_invoice_header AS i
          ON l.SalesInvoiceID = i.SalesInvoiceID

        LEFT JOIN Item AS p
          ON l.ItemID = p.ItemID;

-- VIEW: vw_sales_monthly_invoice_performance
CREATE VIEW "vw_sales_monthly_invoice_performance" AS
SELECT
            CalendarYear,
            CalendarMonth,

            COUNT(*) AS InvoiceCount,

            COUNT(DISTINCT CustomerID)
                AS ObservedInvoicedCustomers,

            SUM(SubTotalMinor)
                AS RecordedInvoiceSubtotalMinor,

            SUM(FreightAmountMinor)
                AS RecordedFreightMinor,

            SUM(TaxAmountMinor)
                AS RecordedTaxMinor,

            SUM(GrandTotalMinor)
                AS RecordedInvoiceGrandTotalMinor,

            MIN(InvoiceDate)
                AS FirstObservedInvoiceDate,

            MAX(InvoiceDate)
                AS LastObservedInvoiceDate,

            'Commercial invoicing, not recognised revenue'
                AS MeasureScope,

            'All recorded invoice statuses'
                AS TransactionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM vw_sales_invoice_header

        GROUP BY
            CalendarYear,
            CalendarMonth;

-- VIEW: vw_sales_monthly_order_performance
CREATE VIEW "vw_sales_monthly_order_performance" AS
SELECT
            CalendarYear,
            CalendarMonth,

            COUNT(*) AS OrderCount,

            COUNT(DISTINCT CustomerID)
                AS ObservedPurchasingCustomers,

            SUM(OrderTotalMinor)
                AS RecordedOrderValueMinor,

            MIN(OrderDate)
                AS FirstObservedOrderDate,

            MAX(OrderDate)
                AS LastObservedOrderDate,

            CASE

                WHEN COUNT(*) > 0

                THEN
                    SUM(OrderTotalMinor)
                    / (100.0 * COUNT(*))

                ELSE NULL

            END AS DiagnosticAverageOrderValue,

            'All recorded order statuses'
                AS TransactionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM vw_sales_order_header

        GROUP BY
            CalendarYear,
            CalendarMonth;

-- VIEW: vw_sales_order_fulfilment
CREATE VIEW "vw_sales_order_fulfilment" AS
WITH shipment_aggregation AS (

            SELECT
                SalesOrderLineID,
                COUNT(*) AS ShipmentLineCount,
                COUNT(DISTINCT ShipmentID)
                    AS ShipmentCount,

                SUM(
                    CAST(QuantityShipped AS REAL)
                ) AS ShippedQuantity,

                SUM(ExtendedStandardCostMinor)
                    AS ShippedStandardCostMinor,

                MIN(ShipmentDate)
                    AS FirstShipmentDate,

                MAX(ShipmentDate)
                    AS LastShipmentDate,

                MAX(DeliveryDate)
                    AS LastObservedDeliveryDate

            FROM vw_sales_shipment_line

            GROUP BY SalesOrderLineID

        ),

        fulfilment AS (

            SELECT
                o.SalesOrderLineID,
                o.SalesOrderID,
                o.CustomerID,
                o.ItemID,
                o.OrderDate,
                o.RequestedDeliveryDate,
                o.OrderStatus,
                o.CalendarYear,
                o.CalendarMonth,

                CAST(o.Quantity AS REAL)
                    AS OrderedQuantity,

                COALESCE(s.ShippedQuantity, 0)
                    AS ShippedQuantity,

                COALESCE(s.ShipmentLineCount, 0)
                    AS ShipmentLineCount,

                COALESCE(s.ShipmentCount, 0)
                    AS ShipmentCount,

                COALESCE(
                    s.ShippedStandardCostMinor, 0
                ) AS ShippedStandardCostMinor,

                s.FirstShipmentDate,
                s.LastShipmentDate,
                s.LastObservedDeliveryDate

            FROM vw_sales_order_line AS o

            LEFT JOIN shipment_aggregation AS s
              ON o.SalesOrderLineID
               = s.SalesOrderLineID

        )

        SELECT
            *,

            MAX(
                OrderedQuantity - ShippedQuantity,
                0
            ) AS UnshippedQuantity,

            CASE

                WHEN OrderedQuantity <= 0
                    THEN 'Nonpositive order quantity'

                WHEN ShipmentLineCount = 0
                    THEN 'No observed shipment'

                WHEN ShippedQuantity >
                     OrderedQuantity + 0.000001
                    THEN 'Overshipped'

                WHEN ShippedQuantity >=
                     OrderedQuantity - 0.000001
                    THEN 'Fully shipped'

                ELSE 'Partially shipped'

            END AS FulfilmentClassification,

            CASE

                WHEN OrderedQuantity > 0

                THEN ROUND(
                    100.0 *
                    MIN(
                        ShippedQuantity,
                        OrderedQuantity
                    ) / OrderedQuantity,
                    6
                )

                ELSE NULL

            END AS DiagnosticFulfilmentPct,

            'Item-level diagnostic only'
                AS QuantityAggregationScope,

            'Provisional' AS ReportingStatus

        FROM fulfilment;

-- VIEW: vw_sales_order_header
CREATE VIEW "vw_sales_order_header" AS
SELECT
            o.*,
        CAST(ROUND(CAST(o."OrderTotal" AS REAL) * 100, 0) AS INTEGER) AS "OrderTotalMinor",
            c.CustomerName,
            c.CustomerSegment,
            c.Region,
            c.Industry,
            CAST(strftime('%Y', o.OrderDate) AS INTEGER) AS CalendarYear,
            CAST(strftime('%m', o.OrderDate) AS INTEGER) AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesOrder AS o

        LEFT JOIN vw_sales_customer AS c
          ON o.CustomerID = c.CustomerID;

-- VIEW: vw_sales_order_line
CREATE VIEW "vw_sales_order_line" AS
SELECT
            l.*,
        CAST(ROUND(CAST(l."BaseListPrice" AS REAL) * 100, 0) AS INTEGER) AS "BaseListPriceMinor",
        CAST(ROUND(CAST(l."UnitPrice" AS REAL) * 100, 0) AS INTEGER) AS "UnitPriceMinor",
        CAST(ROUND(CAST(l."LineTotal" AS REAL) * 100, 0) AS INTEGER) AS "LineTotalMinor",
            o.OrderDate,
            o.RequestedDeliveryDate,
            o.CustomerID,
            o.CustomerSegment,
            o.Region,
            o.Status AS OrderStatus,
            o.CalendarYear,
            o.CalendarMonth,
            o.SalesRepEmployeeID,
            o.CostCenterID,
            CASE
                WHEN i.ItemID IS NULL THEN 0
                ELSE 1
            END AS ItemMatched,
            'Provisional' AS ReportingStatus
        FROM SalesOrderLine AS l

        LEFT JOIN vw_sales_order_header AS o
          ON l.SalesOrderID = o.SalesOrderID

        LEFT JOIN Item AS i
          ON l.ItemID = i.ItemID;

-- VIEW: vw_sales_return_line
CREATE VIEW "vw_sales_return_line" AS
SELECT
            l.*,
        CAST(ROUND(CAST(l."ExtendedStandardCost" AS REAL) * 100, 0) AS INTEGER) AS "ExtendedStandardCostMinor",
            r.ReturnDate,
            r.CustomerID,
            r.SalesOrderID,
            r.WarehouseID,
            r.ReasonCode,
            r.Status AS ReturnStatus,
            s.ShipmentDate,
            s.ItemID AS ShippedItemID,

            CASE
                WHEN l.ItemID = s.ItemID THEN 1
                ELSE 0
            END AS ShipmentItemMatched,

            'Provisional' AS ReportingStatus

        FROM SalesReturnLine AS l

        LEFT JOIN SalesReturn AS r
          ON l.SalesReturnID = r.SalesReturnID

        LEFT JOIN vw_sales_shipment_line AS s
          ON l.ShipmentLineID = s.ShipmentLineID;

-- VIEW: vw_sales_service_billing
CREATE VIEW "vw_sales_service_billing" AS
SELECT
            b.*,
        CAST(ROUND(CAST(b."HourlyRate" AS REAL) * 100, 0) AS INTEGER) AS "HourlyRateMinor",
        CAST(ROUND(CAST(b."LineAmount" AS REAL) * 100, 0) AS INTEGER) AS "LineAmountMinor",
            e.CustomerID,
            e.SalesOrderID,
            e.ItemID,
            e.Status AS EngagementStatus,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM ServiceBillingLine AS b

        LEFT JOIN ServiceEngagement AS e
          ON b.ServiceEngagementID
           = e.ServiceEngagementID;

-- VIEW: vw_sales_service_engagement_summary
CREATE VIEW "vw_sales_service_engagement_summary" AS
WITH billing AS (

            SELECT
                ServiceEngagementID,

                COUNT(*) AS BillingLineCount,

                SUM(
                    CAST(BilledHours AS REAL)
                ) AS BilledHours,

                SUM(LineAmountMinor)
                    AS RecordedBillingMinor

            FROM vw_sales_service_billing

            GROUP BY ServiceEngagementID

        ),

        labour AS (

            SELECT
                ServiceEngagementID,

                COUNT(*) AS TimeEntryCount,

                SUM(
                    CAST(BillableHours AS REAL)
                ) AS RecordedBillableHours,

                SUM(
                    CAST(NonBillableHours AS REAL)
                ) AS RecordedNonBillableHours,

                SUM(ExtendedCostMinor)
                    AS RecordedLabourCostMinor

            FROM vw_sales_service_time

            GROUP BY ServiceEngagementID

        )

        SELECT
            e.*,
        CAST(ROUND(CAST(e."HourlyRate" AS REAL) * 100, 0) AS INTEGER) AS "HourlyRateMinor",

            COALESCE(
                b.BillingLineCount, 0
            ) AS BillingLineCount,

            COALESCE(
                t.TimeEntryCount, 0
            ) AS TimeEntryCount,

            COALESCE(
                b.BilledHours, 0
            ) AS BilledHours,

            COALESCE(
                t.RecordedBillableHours, 0
            ) AS RecordedBillableHours,

            COALESCE(
                t.RecordedNonBillableHours, 0
            ) AS RecordedNonBillableHours,

            COALESCE(
                b.RecordedBillingMinor, 0
            ) AS RecordedBillingMinor,

            COALESCE(
                t.RecordedLabourCostMinor, 0
            ) AS RecordedLabourCostMinor,

            COALESCE(
                b.RecordedBillingMinor, 0
            )

            -

            COALESCE(
                t.RecordedLabourCostMinor, 0
            ) AS DiagnosticLabourContributionMinor,

            'Billing less recorded labour cost only'
                AS ContributionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM ServiceEngagement AS e

        LEFT JOIN billing AS b
          ON e.ServiceEngagementID
           = b.ServiceEngagementID

        LEFT JOIN labour AS t
          ON e.ServiceEngagementID
           = t.ServiceEngagementID;

-- VIEW: vw_sales_service_time
CREATE VIEW "vw_sales_service_time" AS
SELECT
            t.*,
        CAST(ROUND(CAST(t."CostRateUsed" AS REAL) * 100, 0) AS INTEGER) AS "CostRateUsedMinor",
        CAST(ROUND(CAST(t."ExtendedCost" AS REAL) * 100, 0) AS INTEGER) AS "ExtendedCostMinor",
            e.CustomerID,
            e.SalesOrderID,
            e.ItemID,

            CAST(t.BillableHours AS REAL)
            + CAST(t.NonBillableHours AS REAL)
                AS TotalRecordedHours,

            CAST(strftime('%Y', t.WorkDate) AS INTEGER)
                AS CalendarYear,

            CAST(strftime('%m', t.WorkDate) AS INTEGER)
                AS CalendarMonth,

            'Provisional' AS ReportingStatus

        FROM ServiceTimeEntry AS t

        LEFT JOIN ServiceEngagement AS e
          ON t.ServiceEngagementID
           = e.ServiceEngagementID;

-- VIEW: vw_sales_shipment_line
CREATE VIEW "vw_sales_shipment_line" AS
SELECT
            l.*,
        CAST(ROUND(CAST(l."ExtendedStandardCost" AS REAL) * 100, 0) AS INTEGER) AS "ExtendedStandardCostMinor",
            s.SalesOrderID,
            s.ShipmentDate,
            s.DeliveryDate,
            s.WarehouseID,
            s.Status AS ShipmentStatus,
            o.CustomerID,
            o.OrderDate,
            o.RequestedDeliveryDate,
            o.ItemID AS OrderedItemID,
            CASE
                WHEN l.ItemID = o.ItemID THEN 1
                ELSE 0
            END AS OrderItemMatched,
            'Provisional' AS ReportingStatus
        FROM ShipmentLine AS l

        LEFT JOIN Shipment AS s
          ON l.ShipmentID = s.ShipmentID

        LEFT JOIN vw_sales_order_line AS o
          ON l.SalesOrderLineID = o.SalesOrderLineID;

-- VIEW: vw_sales_shipment_return_summary
CREATE VIEW "vw_sales_shipment_return_summary" AS
WITH return_aggregation AS (

            SELECT
                ShipmentLineID,

                COUNT(*) AS ReturnLineCount,

                SUM(
                    CAST(QuantityReturned AS REAL)
                ) AS ReturnedQuantity,

                SUM(ExtendedStandardCostMinor)
                    AS ReturnedStandardCostMinor,

                MIN(ReturnDate)
                    AS FirstReturnDate,

                MAX(ReturnDate)
                    AS LastReturnDate

            FROM vw_sales_return_line

            GROUP BY ShipmentLineID

        )

        SELECT
            s.ShipmentLineID,
            s.ShipmentID,
            s.SalesOrderLineID,
            s.SalesOrderID,
            s.CustomerID,
            s.ItemID,
            s.ShipmentDate,
            s.DeliveryDate,

            CAST(s.QuantityShipped AS REAL)
                AS ShippedQuantity,

            COALESCE(r.ReturnedQuantity, 0)
                AS ReturnedQuantity,

            COALESCE(r.ReturnLineCount, 0)
                AS ReturnLineCount,

            s.ExtendedStandardCostMinor
                AS ShippedStandardCostMinor,

            COALESCE(
                r.ReturnedStandardCostMinor, 0
            ) AS ReturnedStandardCostMinor,

            r.FirstReturnDate,
            r.LastReturnDate,

            CASE

                WHEN CAST(
                    s.QuantityShipped AS REAL
                ) > 0

                THEN ROUND(

                    100.0 *
                    COALESCE(
                        r.ReturnedQuantity, 0
                    ) /

                    CAST(
                        s.QuantityShipped AS REAL
                    ),

                    6
                )

                ELSE NULL

            END AS DiagnosticReturnPct,

            'Shipment-line diagnostic only'
                AS QuantityAggregationScope,

            'Provisional' AS ReportingStatus

        FROM vw_sales_shipment_line AS s

        LEFT JOIN return_aggregation AS r
          ON s.ShipmentLineID = r.ShipmentLineID;
