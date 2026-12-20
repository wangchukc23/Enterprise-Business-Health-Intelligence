let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_departments.csv"), [Delimiter=",", Columns=16, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"DepartmentName", type text}, {"AnalyticalSource", type text}, {"Question", type text}, {"SourceRows", Int64.Type}, {"HistoricalDatedRows", Int64.Type}, {"UndatedRows", Int64.Type}, {"AfterCutoff", Int64.Type}, {"FirstRecordedDate", type date}, {"LastRecordedDate", type date}, {"MonthlyRows", Int64.Type}, {"QuarterlyRows", Int64.Type}, {"PredictiveCandidate", type logical}, {"OperationalApproval", type logical}, {"Restriction", type text}, {"Recommendation", type text}}, "en-US")
in
    Typed
