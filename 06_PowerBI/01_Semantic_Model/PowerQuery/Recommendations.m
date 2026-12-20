let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_recommendations.csv"), [Delimiter=",", Columns=11, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"DepartmentName", type text}, {"Recommendation", type text}, {"Restriction", type text}, {"EvidenceArchive", type text}, {"EvidenceSummary_SHA256", type text}, {"EvidenceReport", type text}, {"EvidenceReport_SHA256", type text}, {"PredictiveModelAssessed", type logical}, {"OperationalApproval", type logical}, {"ProposedActionOnly", type logical}}, "en-US")
in
    Typed
