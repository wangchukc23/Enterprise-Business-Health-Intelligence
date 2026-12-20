let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_dataset_censoring.csv"), [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Eligible", Int64.Type}, {"AfterCutoff", Int64.Type}, {"MissingOrInvalid", Int64.Type}, {"OutsideScope", Int64.Type}, {"PurgedTrain", Int64.Type}, {"PurgedValidation", Int64.Type}}, "en-US")
in
    Typed
