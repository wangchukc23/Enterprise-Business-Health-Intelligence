-- Enterprise Business Health Intelligence
-- Stage 4.2: Generated SQLite schema
-- 82 enterprise tables and 98 proposed foreign keys
-- Decimal values are preserved as exact text.

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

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

CREATE TABLE "BillOfMaterial" (
    "BOMID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ParentItemID" TEXT,
    "VersionNumber" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "Status" TEXT,
    "StandardBatchQuantity" TEXT
);

CREATE TABLE "CostCenter" (
    "CostCenterID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CostCenterName" TEXT,
    "ParentCostCenterID" TEXT,
    "ManagerID" TEXT,
    "IsActive" INTEGER
);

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

CREATE TABLE "Routing" (
    "RoutingID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ParentItemID" TEXT,
    "VersionNumber" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "Status" TEXT
);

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

CREATE TABLE "Warehouse" (
    "WarehouseID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WarehouseName" TEXT,
    "Address" TEXT,
    "City" TEXT,
    "State" TEXT,
    "ManagerID" TEXT
);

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

CREATE TABLE "WorkOrderOperationSchedule" (
    "WorkOrderOperationScheduleID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkOrderOperationID" TEXT COLLATE BINARY,
    "WorkCenterID" TEXT,
    "ScheduleDate" TEXT,
    "ScheduledHours" TEXT,
    FOREIGN KEY ("WorkOrderOperationID")
        REFERENCES "WorkOrderOperation" ("WorkOrderOperationID") ON UPDATE NO ACTION ON DELETE NO ACTION
);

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

COMMIT;
